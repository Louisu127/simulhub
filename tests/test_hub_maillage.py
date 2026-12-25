# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_maillage.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.4 (2026-12-25 : « bille » lue dans jeux_essai/) ; 1.3 (2026-12-22 : délai sur les sous-processus, suite sous Windows) ; 1.2 (2026-12-19 : /BRIC20 dégénéré en penta15, MA9) ; 1.1 (2026-12-19 : /BRIC20 lu, MA8) ; 1.0 (2026-12-17 : lot 5 de la vue 3D)
================================================================================
Tests de vue3d/hub_maillage (MA1–MA7) : lecture de la géométrie d'un .rad et
d'un .inp. Petits fichiers écrits dans tmp_path pour les cas limites, et
le jeu d'essai « bille » (starter et .inp de la même géométrie) pour les
cas réels. Aucun besoin de VTK.
================================================================================
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from vue3d import hub_maillage as m

__version__ = "1.4"

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE / "jeux_essai" / "bille"
STARTER = MODELE / "bille_0000.rad"
INP = MODELE / "bille.inp"


def _i(*valeurs) -> str:
    """Entiers sur 10 caractères, comme une carte RADIOSS."""
    return "".join(f"{v:>10}" for v in valeurs)


def _noeud(n, x, y, z) -> str:
    return f"{n:>10}{x:>20}{y:>20}{z:>20}"


def _ecrire(dossier: Path, nom: str, lignes: list[str]) -> Path:
    chemin = dossier / nom
    chemin.write_text("\n".join(lignes) + "\n", encoding="latin-1")
    return chemin


NOEUDS_CUBE = [_noeud(i + 1, x, y, z) for i, (x, y, z) in enumerate(
    [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)])]


# --- .rad -------------------------------------------------------------------------

def test_rad_minimal(tmp_path):
    """Nœuds, un /BRICK, sa /PART, sa /PROP et son /MAT (MA2, MA4)."""
    chemin = _ecrire(tmp_path, "cube_0000.rad", [
        "#RADIOSS STARTER", "/BEGIN", "cube", _i(2025, 0), "  kg  mm  ms", "  kg  mm  ms",
        "/MAT/ELAST/7", "Acier", "#  rho", "  7.8e-9",
        "/PROP/SOLID/3", "Section", _i(24),
        "/PART/12", "Bloc", "#   prop   mat", _i(3, 7, 0),
        "/NODE", *NOEUDS_CUBE,
        "/BRICK/12", _i(101, 1, 2, 3, 4, 5, 6, 7, 8),
        "/END", "/NODE", _noeud(99, 5, 5, 5),
    ])
    maillage = m.lire_rad(chemin)
    assert maillage.titre == "cube"
    assert maillage.unites == "kg mm ms"
    assert maillage.nombre_noeuds == 8                     # rien après /END
    piece = maillage.pieces[12]
    assert (piece.nom, piece.propriete, piece.materiau) == ("Bloc", 3, 7)
    assert (piece.nom_propriete, piece.nom_materiau, piece.loi) == ("Section", "Acier", "ELAST")
    assert piece.elements == 1
    (bloc,) = maillage.blocs
    assert (bloc.genre, bloc.carte, bloc.numeros) == ("hexa8", "/BRICK", [101])
    connectivite, numeros, ecartes = maillage.connectivite(bloc)
    assert connectivite.tolist() == [[0, 1, 2, 3, 4, 5, 6, 7]] and ecartes == 0


def test_rad_shell_triangle_et_tetra10_sur_deux_lignes(tmp_path):
    """/SHELL au 4e nœud nul ou répété = triangle ; /TETRA10 : numéro puis nœuds."""
    chemin = _ecrire(tmp_path, "c_0000.rad", [
        "/NODE", *NOEUDS_CUBE,
        "/SHELL/1", _i(1, 1, 2, 3, 4), _i(2, 1, 2, 3, 0), _i(3, 1, 2, 3, 3),
        "/TETRA10/2", _i(5), _i(1, 2, 3, 5, 6, 7, 8, 4, 1, 2),
    ])
    maillage = m.lire_rad(chemin)
    par_genre = {b.genre: b.numeros for b in maillage.blocs}
    assert par_genre == {"quad4": [1], "tri3": [2, 3], "tetra10": [5]}
    assert maillage.pieces[1].elements == 3                # pièce sans /PART : créée


def test_rad_format_libre_relu_aux_espaces(tmp_path):
    """MA4 : une ligne qui ne se lit pas en colonnes est relue aux espaces."""
    chemin = _ecrire(tmp_path, "l_0000.rad", [
        "/NODE", "1 0.0 0.0 0.0", "2, 1.0, 0.0, 0.0", "3 0 1 0",
        "/SH3N/4", "7 1 2 3",
    ])
    maillage = m.lire_rad(chemin)
    assert maillage.ids.tolist() == [1, 2, 3]
    assert maillage.coordonnees[1].tolist() == [1.0, 0.0, 0.0]
    assert maillage.blocs[0].numeros == [7]


def test_rad_ligne_illisible_et_carte_non_lue(tmp_path):
    """MA3 : ligne illisible = avertissement ; carte d'éléments inconnue = comptée."""
    chemin = _ecrire(tmp_path, "x_0000.rad", [
        "/NODE", *NOEUDS_CUBE, "     abc        def",
        "/SHEL16/1", _i(1, 1, 2, 3, 4, 5, 6, 7, 8), _i(1, 2), _i(3),
        "/GRNOD/PART/4", "par pièce", _i(1),
        "/GRNOD/NODE/5", "coin", _i(1, 2, 3), _i(8),
    ])
    maillage = m.lire_rad(chemin)
    assert maillage.nombre_noeuds == 8
    assert any("abc" in a for a in maillage.avertissements)
    assert maillage.ignorees == {"/SHEL16": 3}
    assert maillage.groupes[4].lu is False and maillage.groupes[4].genre == "PART"
    assert maillage.groupes[5].noeuds == [1, 2, 3, 8]


def test_rad_noeud_absent_ecarte_a_la_connectivite(tmp_path):
    """MA3 / MO4 : un élément qui cite un nœud absent est compté, pas affiché."""
    chemin = _ecrire(tmp_path, "a_0000.rad", [
        "/NODE", *NOEUDS_CUBE,
        "/TETRA4/1", _i(1, 1, 2, 3, 5), _i(2, 1, 2, 3, 999),
    ])
    maillage = m.lire_rad(chemin)
    connectivite, numeros, ecartes = maillage.connectivite(maillage.blocs[0])
    assert numeros.tolist() == [1] and ecartes == 1 and connectivite.shape == (1, 4)


def test_rad_include_suivi_et_boucle_refusee(tmp_path):
    """MA4 : #include relatif suivi ; un fichier qui s'inclut lui-même est refusé."""
    (tmp_path / "sous").mkdir()
    _ecrire(tmp_path / "sous", "noeuds.inc", ["/NODE", *NOEUDS_CUBE[:4], "#include noeuds.inc"])
    chemin = _ecrire(tmp_path, "i_0000.rad", [
        "#include sous/noeuds.inc", "#include absent.inc", "/SH3N/1", _i(1, 1, 2, 3),
    ])
    maillage = m.lire_rad(chemin)
    assert maillage.nombre_noeuds == 4
    assert len(maillage.fichiers) == 2
    assert any("boucle" in a for a in maillage.avertissements)
    assert any("absent.inc" in a for a in maillage.avertissements)


def test_rad_sans_noeud_refuse(tmp_path):
    """MA3 : le moteur (_0001.rad) n'a pas de géométrie : message clair."""
    chemin = _ecrire(tmp_path, "c_0001.rad", ["/RUN/c/1", "  10.0", "/END"])
    with pytest.raises(m.ErreurMaillage, match="Aucun nœud"):
        m.lire_rad(chemin)


def test_rad_latin1(tmp_path):
    """MA1 : un titre en latin-1 ne bloque pas la lecture."""
    chemin = tmp_path / "e_0000.rad"
    chemin.write_bytes(b"/PART/1\nPi\xe8ce\n" + _i(0, 0).encode() + b"\n/NODE\n"
                       + "\n".join(NOEUDS_CUBE).encode() + b"\n")
    assert m.lire_rad(chemin).pieces[1].nom == "Pièce"


def test_lire_modele_extension_inconnue(tmp_path):
    with pytest.raises(m.ErreurMaillage, match="non pris en charge"):
        m.lire_modele(tmp_path / "x.stp")


def test_lecture_seule(tmp_path):
    """MA1 : lire ne change pas le fichier."""
    chemin = _ecrire(tmp_path, "c_0000.rad", ["/NODE", *NOEUDS_CUBE])
    avant = chemin.read_bytes()
    m.lire_modele(chemin)
    assert chemin.read_bytes() == avant
    assert sorted(p.name for p in tmp_path.iterdir()) == ["c_0000.rad"]


# --- .inp -------------------------------------------------------------------------

def test_inp_minimal(tmp_path):
    """MA6 : pièce par Elset de *Element, matériau par la section (même via un *Elset)."""
    chemin = _ecrire(tmp_path, "c.inp", [
        "*Heading", "Mon cube", "** commentaire",
        "*Node", *[f"{i}, {x}, {y}, {z}" for i, (x, y, z) in enumerate(
            [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], start=1)],
        "*Element, Type=C3D8R, Elset=Bloc", "10, 1, 2, 3, 4, 5, 6, 7, 8",
        "*Element, type=S3, ELSET=Peau", "20, 1, 2, 3",
        "*Element, Type=C3D27, Elset=Bloc", "30, 1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 6, 7",
        "*Nset, Nset=Bas, generate", "1, 4, 1",
        "*Elset, Elset=SECT", "Bloc",
        "*Material, Name=Acier",
        "*Solid section, Elset=SECT, Material=Acier",
    ])
    maillage = m.lire_inp(chemin)
    assert maillage.titre == "Mon cube"
    assert [(p.numero, p.nom, p.elements) for p in maillage.pieces.values()] == [(1, "Bloc", 1), (2, "Peau", 1)]
    assert maillage.pieces[1].nom_materiau == "Acier"
    assert maillage.pieces[1].nom_propriete == "Solid Section (SECT)"
    assert maillage.pieces[2].nom_materiau == ""
    assert maillage.groupes[1].noeuds == [1, 2, 3, 4]
    assert maillage.ignorees == {"C3D27": 1}


def test_inp_element_sur_deux_lignes(tmp_path):
    """Un élément dont la ligne finit par une virgule continue à la ligne suivante."""
    noeuds = [f"{i}, {i}., 0., 0." for i in range(1, 21)]
    chemin = _ecrire(tmp_path, "q.inp", [
        "*Node", *noeuds, "*Element, Type=C3D20, Elset=Q",
        "1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,", "16, 17, 18, 19, 20",
    ])
    (bloc,) = m.lire_inp(chemin).blocs
    assert bloc.genre == "hexa20" and bloc.noeuds[0] == tuple(range(1, 21))


# --- jeu d'essai « bille » -----------------------------------------------------------

@pytest.fixture(scope="module")
def bille():
    if not STARTER.is_file() or not INP.is_file():
        pytest.skip("jeu d'essai absent")
    return m.lire_rad(STARTER), m.lire_inp(INP)


def test_bille_meme_geometrie_en_rad_et_en_inp(bille):
    """inp2rad garde les numéros : mêmes nœuds, mêmes éléments, mêmes coordonnées."""
    rad, inp = bille
    assert rad.nombre_noeuds == inp.nombre_noeuds == 18334
    assert rad.elements_par_genre() == {"/BRICK": 9000, "/TETRA10": 4917}
    assert inp.elements_par_genre() == {"C3D8": 9000, "C3D10": 4917}
    assert np.allclose(rad.coordonnees, inp.coordonnees)
    assert rad.pieces[2].nom_materiau == "PU 60ShA" and rad.pieces[2].loi == "OGDEN"
    assert inp.pieces[1].nom_materiau == "S235"
    assert rad.avertissements == [] and inp.avertissements == []


@pytest.mark.parametrize("rang", [0, 1])
def test_bille_noeuds_milieux_du_tetra10_dans_l_ordre_vtk(bille, rang):
    """MA5 : nœuds 5 à 10 au milieu des arêtes 1-2, 2-3, 3-1, 1-4, 2-4, 3-4."""
    maillage = bille[rang]
    (bloc,) = [b for b in maillage.blocs if b.genre == "tetra10"]
    connectivite, _numeros, _ecartes = maillage.connectivite(bloc)
    x = maillage.coordonnees[connectivite]
    for k, (a, b) in enumerate([(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]):
        assert np.allclose(x[:, 4 + k], (x[:, a] + x[:, b]) / 2, atol=1e-6)


def test_module_sans_vtk_ni_qt():
    """MA7 : importer le module ne charge ni VTK ni Qt (Python neuf)."""
    code = ("import sys; import vue3d.hub_maillage; "
            "print(any(n.startswith(('vtkmodules', 'PySide6')) for n in sys.modules))")
    sortie = subprocess.run([sys.executable, "-c", code], cwd=RACINE, capture_output=True,
                            text=True, check=True, timeout=120)
    assert sortie.stdout.strip() == "False"


# --- MA8 (1.1) : /BRIC20 ------------------------------------------------------

def _bric20(numero, noeuds_radioss):
    """Trois lignes d'un /BRIC20 : numéro + 8 nœuds, 8 nœuds, 4 nœuds."""
    n = noeuds_radioss
    return [_i(numero, *n[0:8]), _i(*n[8:16]), _i(*n[16:20])]


def test_rad_bric20_sur_trois_lignes_dans_l_ordre_vtk(tmp_path):
    """MA8 : milieux Radioss (bas, verticales, haut) remis dans l'ordre VTK
    (bas, haut, verticales)."""
    noeuds = [_noeud(k, k, 0, 0) for k in range(1, 21)]
    chemin = _ecrire(tmp_path, "h_0000.rad", [
        "/NODE", *noeuds,
        "/BRIC20/3", *_bric20(7, list(range(1, 21))),
    ])
    maillage = m.lire_rad(chemin)
    (bloc,) = maillage.blocs
    assert (bloc.genre, bloc.carte, bloc.numeros) == ("hexa20", "/BRIC20", [7])
    assert list(bloc.noeuds[0]) == list(range(1, 13)) + [17, 18, 19, 20] + [13, 14, 15, 16]
    assert maillage.ignorees == {}
    assert maillage.pieces[3].elements == 1


def test_rad_bric20_milieu_nul_ecarte_avec_avertissement(tmp_path):
    """MA8, cas limite : un milieu nul (arête linéaire pour Radioss) ne tient
    pas dans une cellule VTK à 20 nœuds : élément écarté, avertissement."""
    noeuds = [_noeud(k, k, 0, 0) for k in range(1, 21)]
    liste = list(range(1, 21))
    liste[12] = 0
    chemin = _ecrire(tmp_path, "z_0000.rad", [
        "/NODE", *noeuds,
        "/BRIC20/1", *_bric20(1, liste), *_bric20(2, list(range(1, 21))),
    ])
    maillage = m.lire_rad(chemin)
    (bloc,) = maillage.blocs
    assert bloc.numeros == [2]
    assert any("manquant" in a for a in maillage.avertissements)



def test_rad_bric20_degenere_lu_comme_penta15(tmp_path):
    """MA9 : coins 3 = 4 et 7 = 8 -> VTK_QUADRATIC_WEDGE ; milieux des arêtes
    écrasées (0) ignorés, sans avertissement."""
    noeuds = [_noeud(k, k, 0, 0) for k in range(1, 16)]
    # Ordre /BRIC20 écrit par inp2rad pour un C3D15 de nœuds 1..15 (IR5).
    radioss = [1, 2, 3, 3, 4, 5, 6, 6, 7, 8, 0, 9, 13, 14, 15, 15, 10, 11, 0, 12]
    chemin = _ecrire(tmp_path, "p_0000.rad", ["/NODE", *noeuds, "/BRIC20/1", *_bric20(4, radioss)])
    maillage = m.lire_rad(chemin)
    (bloc,) = maillage.blocs
    assert (bloc.genre, bloc.numeros) == ("penta15", [4])
    assert list(bloc.noeuds[0]) == list(range(1, 16))
    assert maillage.avertissements == []
