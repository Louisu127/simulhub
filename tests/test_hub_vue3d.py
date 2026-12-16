# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.3 (2026-12-16 : incrustations, temps affiché, capture, P9–P11) ; 1.2 (2026-12-16 : lecture réduite, P8) ; 1.1 (2026-12-16 : module dans vue3d/ ; fenêtre fournie, P6–P7) ; 1.0 (2026-12-14)
================================================================================
Tests du pipeline des vues 3D (P1–P5) sur un vrai fichier du convertisseur
Kitware (jeux_essai/vue3d/Impact.vtkhdf, voir son LISEZMOI). Aucun rendu
n'est fait : seuls les filtres tournent, ce qui marche sans carte graphique.
Ignoré si VTK n'est pas installé (poste de bureau).
================================================================================
"""

from __future__ import annotations

from pathlib import Path

import pytest

vtk = pytest.importorskip("vtkmodules.vtkIOHDF")

from vue3d import hub_vue3d as v  # noqa: E402

__version__ = "1.3"

FICHIER = Path(__file__).resolve().parents[1] / "jeux_essai" / "vue3d" / "Impact.vtkhdf"


@pytest.fixture(scope="module")
def vue():
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    vue = v.Vue3D()
    vue.ouvrir(FICHIER)
    return vue


def _cellules(vue, nom):
    """Cellules VOLUMIQUES envoyées au filtre de surface (après seuil et
    coupe). La surface elle-même ne convient pas : retirer des éléments
    érodés fait apparaître des faces internes et peut l'agrandir."""
    piece = next(p for p in vue.pieces if p.nom == nom)
    return piece.surface.GetInput().GetNumberOfCells()


def test_ouverture(vue):
    assert vue.nombre_de_pas == 2
    assert vue.noms_pieces() == ["Impactor_2", "Plate_1", "Impactor_2138", "Plate_SPH_5"]


def test_champs_union_des_pieces(vue):
    """P2 : un champ présent dans une seule pièce reste proposé."""
    cles = [c.cle for c in vue.champs()]
    assert "point:Velocity" in cles
    assert "point:SPH_Diameter" in cles                 # pièce SPH seulement
    assert "cellule:Strs Intg Point111  _3D" in cles    # plaque seulement
    assert cles.index("point:Velocity") < cles.index("cellule:Part_ID")


def test_erodes_masques(vue):
    """P3 : la plaque perd ses 50 éléments à 0, les autres pièces rien."""
    vue.eroder = False
    vue.axe_coupe = ""
    vue.mettre_a_jour()
    avant = {n: _cellules(vue, n) for n in vue.noms_pieces()}
    plaque = next(p for p in vue.pieces if p.nom == "Plate_1")
    vue.eroder = True
    vue.mettre_a_jour()
    apres = {n: _cellules(vue, n) for n in vue.noms_pieces()}
    assert avant["Plate_1"] - apres["Plate_1"] == 50
    assert plaque.entree.GetNumberOfCells() == 1875
    for nom in ("Impactor_2", "Impactor_2138", "Plate_SPH_5"):
        assert apres[nom] == avant[nom]


def test_piece_sans_le_champ_reste_visible_en_gris(vue):
    """P4."""
    vue.choisir_champ("point:SPH_Diameter")
    vue.mettre_a_jour()
    plaque = next(p for p in vue.pieces if p.nom == "Plate_1")
    sph = next(p for p in vue.pieces if p.nom == "Plate_SPH_5")
    assert plaque.acteur.GetVisibility() and not plaque.mapper.GetScalarVisibility()
    assert sph.mapper.GetScalarVisibility()


def test_echelle_commune_et_figee(vue):
    """P5."""
    vue.choisir_champ("point:Velocity")
    vue.mettre_a_jour()
    bas, haut = vue.plage
    assert haut > bas >= 0
    vue.plage_figee = (0.0, 10.0)
    vue.mettre_a_jour()
    assert vue.plage == (0.0, 10.0)
    vue.plage_figee = None


def test_coupe_reduit_le_modele(vue):
    vue.axe_coupe = ""
    vue.mettre_a_jour()
    entier = _cellules(vue, "Plate_SPH_5")
    vue.axe_coupe = "x"
    vue.position_coupe = 0.5
    vue.mettre_a_jour()
    assert 0 < _cellules(vue, "Plate_SPH_5") < entier
    vue.axe_coupe = ""


def test_pas_borne(vue):
    vue.choisir_pas(99)
    assert vue.pas == 1
    vue.choisir_pas(-3)
    assert vue.pas == 0


def test_piece_masquee(vue):
    vue.montrer_piece("Impactor_2", False)
    vue.mettre_a_jour()
    assert not next(p for p in vue.pieces if p.nom == "Impactor_2").acteur.GetVisibility()
    vue.montrer_piece("Impactor_2", True)


def test_fichier_absent_ou_illisible(tmp_path):
    vue = v.Vue3D()
    with pytest.raises(v.ErreurVue3D):
        vue.ouvrir(tmp_path / "absent.vtkhdf")
    faux = tmp_path / "faux.vtkhdf"
    faux.write_text("pas du hdf5")
    with pytest.raises(v.ErreurVue3D):
        vue.ouvrir(faux)


def test_retirer_erodes_garde_moins_un():
    """P3 : -1 (pas d'information) est gardé, seul 0 est masqué."""
    from vtkmodules.util import numpy_support
    from vtkmodules.vtkCommonDataModel import VTK_VERTEX, vtkUnstructuredGrid
    from vtkmodules.vtkCommonCore import vtkPoints
    import numpy as np
    grille = vtkUnstructuredGrid()
    points = vtkPoints()
    for i in range(3):
        points.InsertNextPoint(i, 0, 0)
        grille.InsertNextCell(VTK_VERTEX, 1, [i])
    grille.SetPoints(points)
    tableau = numpy_support.numpy_to_vtk(np.array([-1, 0, 1], dtype=np.int8), deep=True)
    tableau.SetName(v.CHAMP_EROSION)
    grille.GetCellData().AddArray(tableau)
    assert v._retirer_erodes(grille, tableau).GetNumberOfCells() == 2


def test_resume_serialisable(vue):
    import json
    json.dumps(vue.resume())


# --- VERSION 1.1 : fenêtre fournie par l'interface (P7) ---------------------------

def _fenetre_d_interface():
    """Fenêtre comme celle d'un widget Qt : hors écran ici, avec un
    interacteur réglé par « l'interface ». Aucun rendu n'est lancé."""
    from vtkmodules.vtkRenderingCore import vtkRenderWindow, vtkRenderWindowInteractor
    fenetre = vtkRenderWindow()
    fenetre.SetOffScreenRendering(1)
    interacteur = vtkRenderWindowInteractor()
    interacteur.SetRenderWindow(fenetre)
    return fenetre, interacteur


def test_fenetre_fournie_recoit_le_renderer_sans_rien_changer():
    """P7 : le renderer est ajouté ; fenêtre, interacteur et style restent
    ceux de l'interface."""
    fenetre, interacteur = _fenetre_d_interface()
    style_avant = interacteur.GetInteractorStyle()
    vue = v.Vue3D(fenetre=fenetre)
    assert vue.fenetre is fenetre
    assert vue.interacteur is interacteur
    assert interacteur.GetInteractorStyle() is style_avant
    assert fenetre.GetRenderers().IsItemPresent(vue.renderer)
    assert fenetre.GetOffScreenRendering() == 1


def test_fenetre_fournie_sans_interacteur():
    """Cas limite P7 : une fenêtre sans interacteur n'en reçoit pas un."""
    from vtkmodules.vtkRenderingCore import vtkRenderWindow
    fenetre = vtkRenderWindow()
    fenetre.SetOffScreenRendering(1)
    vue = v.Vue3D(fenetre=fenetre)
    assert vue.interacteur is None
    assert fenetre.GetInteractor() is None


def test_fenetre_fournie_ignore_hors_ecran():
    """P7 : « hors_ecran » ne touche pas une fenêtre fournie."""
    # On compare avant / après plutôt qu'à 0 : sans écran (Linux, EGL), VTK
    # force lui-même le hors écran et refuse la valeur 0.
    fenetre, _ = _fenetre_d_interface()
    fenetre.SetOffScreenRendering(0)
    avant = fenetre.GetOffScreenRendering()
    v.Vue3D(hors_ecran=not avant, fenetre=fenetre)
    assert fenetre.GetOffScreenRendering() == avant


def test_fenetre_fournie_memes_filtres():
    """Le calcul ne dépend pas de qui fournit la fenêtre."""
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    fenetre, _ = _fenetre_d_interface()
    a, b = v.Vue3D(), v.Vue3D(fenetre=fenetre)
    for vue in (a, b):
        vue.ouvrir(FICHIER)
        vue.choisir_pas(1)
        vue.choisir_champ("point:Velocity")
        vue.mettre_a_jour()
    assert a.plage == b.plage
    assert [_cellules(a, n) for n in a.noms_pieces()] == [_cellules(b, n) for n in b.noms_pieces()]


# --- VERSION 1.2 : seul le champ affiché est lu (P8) --------------------------------

def _noms(donnees):
    return {donnees.GetArrayName(i) for i in range(donnees.GetNumberOfArrays())}


@pytest.fixture
def vue_neuve():
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    vue = v.Vue3D()
    vue.ouvrir(FICHIER)
    return vue


def test_seul_le_champ_affiche_est_lu(vue_neuve):
    vue_neuve.choisir_champ("point:Velocity")
    plaque = next(p for p in vue_neuve.pieces if p.nom == "Plate_1")
    assert _noms(plaque.entree.GetPointData()) == {"Velocity"}
    assert _noms(plaque.entree.GetCellData()) == {"Erosion_status"}


def test_changer_de_champ_relit_le_pas(vue_neuve):
    vue_neuve.choisir_pas(1)
    vue_neuve.choisir_champ("point:Velocity")
    vue_neuve.choisir_champ("point:Displacement")
    plaque = next(p for p in vue_neuve.pieces if p.nom == "Plate_1")
    assert _noms(plaque.entree.GetPointData()) == {"Displacement"}
    assert vue_neuve.pas == 1                      # le pas courant est gardé


def test_sans_champ_seul_erosion_est_lu(vue_neuve):
    """Cas limite : couleur unie, mais P3 a toujours son tableau."""
    vue_neuve.choisir_champ("")
    plaque = next(p for p in vue_neuve.pieces if p.nom == "Plate_1")
    assert _noms(plaque.entree.GetPointData()) == set()
    assert _noms(plaque.entree.GetCellData()) == {"Erosion_status"}


def test_liste_des_champs_complete_malgre_la_lecture_reduite(vue_neuve):
    """P8 : la liste vient du fichier, pas de ce qui est chargé."""
    vue_neuve.choisir_champ("point:Velocity")
    cles = [c.cle for c in vue_neuve.champs()]
    assert "point:SPH_Diameter" in cles and "cellule:Part_ID" in cles


def test_champ_inconnu_ne_casse_rien(vue_neuve):
    """Cas limite : un champ absent du fichier donne des pièces grises (P4)."""
    vue_neuve.choisir_champ("point:Inexistant")
    vue_neuve.mettre_a_jour()
    for piece in vue_neuve.pieces:
        assert not piece.mapper.GetScalarVisibility()


# --- VERSION 1.3 : temps affiché (P9), incrustations (P10), capture (P11) -----------

@pytest.fixture
def vue_incrustee():
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    vue = v.Vue3D(incrustations=True)
    vue.ouvrir(FICHIER)
    return vue


def test_temps_affiche_decale_et_mis_a_l_echelle(vue_neuve):
    """P9 : comme Temporal Shift Scale ; le pas lu ne change pas."""
    brut = vue_neuve.temps[1]
    vue_neuve.choisir_pas(1)
    vue_neuve.regler_temps(origine=brut / 2, echelle=1000, unite="ms")
    assert vue_neuve.temps_affiche() == pytest.approx((brut - brut / 2) * 1000)
    assert vue_neuve.texte_du_temps().endswith(" ms")
    assert vue_neuve.pas == 1 and vue_neuve.temps[1] == brut


def test_temps_affiche_d_un_autre_pas_borne(vue_neuve):
    """Cas limite : un pas hors série est ramené dans la série."""
    assert vue_neuve.temps_affiche(99) == vue_neuve.temps_affiche(vue_neuve.nombre_de_pas - 1)
    assert vue_neuve.temps_affiche(-5) == vue_neuve.temps_affiche(0)


@pytest.mark.parametrize("echelle", [0, float("nan"), float("inf")])
def test_echelle_de_temps_invalide_refusee(vue_neuve, echelle):
    """P9, cas limite : tous les pas afficheraient la même valeur."""
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.regler_temps(echelle=echelle)
    assert vue_neuve.echelle_temps == 1.0                  # réglage précédent gardé


def test_sans_incrustations_par_defaut(vue_neuve):
    """P10 : le serveur (défaut) n'a ni barre ni texte dans sa scène."""
    vue_neuve.choisir_champ("point:Velocity")
    vue_neuve.mettre_a_jour()
    assert vue_neuve.barre is None and vue_neuve.texte is None
    props = vue_neuve.renderer.GetViewProps()
    assert not any(props.GetItemAsObject(i).IsA("vtkActor2D")
                   for i in range(props.GetNumberOfItems()))


def test_incrustations_suivent_le_champ_et_le_temps(vue_incrustee):
    vue = vue_incrustee
    vue.mettre_a_jour()
    assert not vue.barre.GetVisibility()                   # pas de champ : pas de barre
    vue.choisir_champ("point:Velocity")
    vue.regler_temps(echelle=1000, unite="ms")
    vue.mettre_a_jour()
    assert vue.barre.GetVisibility() and vue.barre.GetTitle() == "Velocity"
    texte = vue.texte.GetInput()
    assert "Impact" in texte and "Velocity" in texte and texte.endswith("ms")


def test_incrustations_masquables(vue_incrustee):
    vue_incrustee.choisir_champ("point:Velocity")
    vue_incrustee.montrer_incrustations = False
    vue_incrustee.mettre_a_jour()
    assert not vue_incrustee.barre.GetVisibility() and not vue_incrustee.texte.GetVisibility()


def _rendu_possible(vue) -> bool:
    """Le rendu hors écran marche-t-il ici ? (sinon les captures sont ignorées)."""
    try:
        vue.fenetre.SetSize(64, 48)
        return vue.capture().mean() > 0
    except Exception:  # noqa: BLE001
        return False


def test_capture_dimensions_paires_et_agrandissement(vue_incrustee):
    """P11 : RGB, lignes de haut en bas, dimensions paires."""
    vue = vue_incrustee
    vue.choisir_champ("point:Velocity")
    vue.mettre_a_jour()
    vue.recadrer()
    if not _rendu_possible(vue):
        pytest.skip("pas de rendu OpenGL hors écran sur cette machine")
    vue.fenetre.SetSize(201, 151)
    image = vue.capture()
    assert image.shape == (150, 200, 3) and image.dtype.name == "uint8"
    assert vue.capture(2).shape == (302, 402, 3)               # 2 x (151, 201), déjà pairs
    assert vue.texte.GetTextProperty().GetFontSize() == 16     # taille rendue après x2


def test_capture_facteur_invalide(vue_incrustee):
    """Cas limite P11."""
    with pytest.raises(v.ErreurVue3D):
        vue_incrustee.capture(0)


def test_png_en_memoire(vue_incrustee):
    """P11 : des octets PNG, aucun fichier écrit."""
    vue = vue_incrustee
    vue.mettre_a_jour()
    if not _rendu_possible(vue):
        pytest.skip("pas de rendu OpenGL hors écran sur cette machine")
    donnees = vue.png()
    assert donnees[:8] == b"\x89PNG\r\n\x1a\n"


def test_resume_contient_le_temps_affiche(vue_neuve):
    vue_neuve.regler_temps(echelle=2, unite="u")
    resume = vue_neuve.resume()
    assert resume["temps_affiche"] == pytest.approx(resume["temps"] * 2)
    assert resume["texte_temps"].endswith(" u")
