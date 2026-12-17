# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.7 (2026-12-17 : couleur des pièces sans champ, P20) ; 1.6 (2026-12-17 : échelle de couleur P18, vues P19) ; 1.5 (2026-12-17 : courbe de la sonde, P17) ; 1.4 (2026-12-17 : lot 4, déformée, composantes, sonde, min/max, P12–P16) ; 1.3 (2026-12-16 : incrustations, temps affiché, capture, P9–P11) ; 1.2 (2026-12-16 : lecture réduite, P8) ; 1.1 (2026-12-16 : module dans vue3d/ ; fenêtre fournie, P6–P7) ; 1.0 (2026-12-14)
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

__version__ = "1.6"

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
    # P14 (1.5) : les numéros RADIOSS sont lus aussi.
    assert _noms(plaque.entree.GetPointData()) == {"Velocity", "NODE_ID"}
    assert _noms(plaque.entree.GetCellData()) == {"Erosion_status", "Element_ID"}


def test_changer_de_champ_relit_le_pas(vue_neuve):
    vue_neuve.choisir_pas(1)
    vue_neuve.choisir_champ("point:Velocity")
    vue_neuve.choisir_champ("point:Displacement")
    plaque = next(p for p in vue_neuve.pieces if p.nom == "Plate_1")
    assert _noms(plaque.entree.GetPointData()) == {"Displacement", "NODE_ID"}
    assert vue_neuve.pas == 1                      # le pas courant est gardé


def test_sans_champ_seul_erosion_est_lu(vue_neuve):
    """Cas limite : couleur unie, mais P3 a toujours son tableau."""
    vue_neuve.choisir_champ("")
    plaque = next(p for p in vue_neuve.pieces if p.nom == "Plate_1")
    assert _noms(plaque.entree.GetPointData()) == {"NODE_ID"}
    assert _noms(plaque.entree.GetCellData()) == {"Erosion_status", "Element_ID"}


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
    assert vue.barre.GetVisibility() and vue.barre.GetTitle() == "Norme"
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


# --- VERSION 1.4 : analyse (P12–P16) ---------------------------------------------------

import json  # noqa: E402

import numpy as np  # noqa: E402
from vtkmodules.util import numpy_support  # noqa: E402

TENSEUR = "cellule:Strs Intg Point111  _3D"


def _np(donnees, nom, lieu="point"):
    attributs = donnees.GetPointData() if lieu == "point" else donnees.GetCellData()
    return numpy_support.vtk_to_numpy(attributs.GetArray(nom))


def _plaque(vue):
    return next(p for p in vue.pieces if p.nom == "Plate_1")


# Grandeurs dérivées : fonctions pures (P13)

def test_von_mises_traction_et_cisaillement():
    traction = np.array([[100.0, 0, 0, 0, 0, 0]])
    cisaillement = np.array([[0.0, 0, 0, 0, 0, 10.0]])      # XZ seul
    assert v.valeurs_derivees(traction, v.TENSEUR_3D, "vm")[0] == pytest.approx(100.0)
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_3D, "vm")[0] == pytest.approx(10 * 3 ** 0.5)


def test_von_mises_hydrostatique_nul_et_pression():
    hydro = np.array([[-50.0, -50.0, -50.0, 0, 0, 0]])
    assert v.valeurs_derivees(hydro, v.TENSEUR_3D, "vm")[0] == pytest.approx(0.0, abs=1e-12)
    assert v.valeurs_derivees(hydro, v.TENSEUR_3D, "pression")[0] == pytest.approx(50.0)


def test_principales_3d():
    diagonal = np.array([[3.0, -1.0, 2.0, 0, 0, 0]])
    assert [v.valeurs_derivees(diagonal, v.TENSEUR_3D, c)[0] for c in ("s1", "s2", "s3")] == \
        pytest.approx([3.0, 2.0, -1.0])
    cisaillement = np.array([[0.0, 0, 0, 5.0, 0, 0]])         # XY seul : +-5
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_3D, "s1")[0] == pytest.approx(5.0)
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_3D, "s3")[0] == pytest.approx(-5.0)


def test_tenseur_2d_contraintes_planes():
    traction = np.array([[200.0, 0.0, 0.0]])
    assert v.valeurs_derivees(traction, v.TENSEUR_2D, "vm")[0] == pytest.approx(200.0)
    biaxial = np.array([[100.0, 100.0, 0.0]])                 # equi-biaxial : VM = sigma
    assert v.valeurs_derivees(biaxial, v.TENSEUR_2D, "vm")[0] == pytest.approx(100.0)
    cisaillement = np.array([[0.0, 0.0, 4.0]])
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_2D, "s1")[0] == pytest.approx(4.0)
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_2D, "s2")[0] == pytest.approx(-4.0)
    assert v.valeurs_derivees(cisaillement, v.TENSEUR_2D, "xy")[0] == pytest.approx(4.0)


def test_vecteur_norme_et_composante():
    a = np.array([[3.0, 4.0, 0.0]])
    assert v.valeurs_derivees(a, v.VECTEUR, "norme")[0] == pytest.approx(5.0)
    assert v.valeurs_derivees(a, v.VECTEUR, "y")[0] == pytest.approx(4.0)


def test_derivees_cas_limites():
    """Cas limites : aucune ligne, et code inconnu pour le genre."""
    assert v.valeurs_derivees(np.empty((0, 6)), v.TENSEUR_3D, "s1").shape == (0,)
    with pytest.raises(v.ErreurVue3D):
        v.valeurs_derivees(np.ones((2, 3)), v.VECTEUR, "vm")
    with pytest.raises(v.ErreurVue3D):
        v.valeurs_derivees(np.ones((2, 9)), v.AUTRE, "c10")


def test_genre_du_tableau():
    assert v.genre_du_tableau(v.Champ("cellule", "Stress_3D"), 6) == v.TENSEUR_3D
    assert v.genre_du_tableau(v.Champ("cellule", "Stress_2D"), 3) == v.TENSEUR_2D
    assert v.genre_du_tableau(v.Champ("point", "Velocity"), 3) == v.VECTEUR
    assert v.genre_du_tableau(v.Champ("cellule", "Plastic Strain_3D"), 1) == v.SCALAIRE
    assert v.genre_du_tableau(v.Champ("cellule", "Tens_1D"), 9) == v.AUTRE


# Composantes dans la vue (P13)

def test_tenseur_en_von_mises_par_defaut(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.mettre_a_jour()
    assert vue_neuve.composante_affichee() == "vm"
    assert "Von Mises" in vue_neuve.libelle_champ()
    codes = [c for c, _ in vue_neuve.composantes()]
    assert codes[:2] == ["vm", "pression"] and "xz" in codes


def test_changer_de_composante_change_l_echelle(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.mettre_a_jour()
    von_mises = vue_neuve.plage
    vue_neuve.choisir_composante("pression")
    vue_neuve.mettre_a_jour()
    assert vue_neuve.plage != von_mises and vue_neuve.plage[0] < 0 < von_mises[0]


def test_composante_inconnue_revient_au_defaut(vue_neuve):
    """Cas limite : un code d'un autre genre n'empêche pas d'afficher."""
    vue_neuve.choisir_champ("point:Velocity")
    vue_neuve.choisir_composante("vm")
    vue_neuve.mettre_a_jour()
    assert vue_neuve.composante_affichee() == "norme"


def test_scalaire_sans_composante(vue_neuve):
    vue_neuve.choisir_champ("cellule:Part_ID")
    assert vue_neuve.composantes() == [] and vue_neuve.composante_affichee() == ""


# Déformée (P12)

def test_deformee_zero_rend_la_geometrie_initiale(vue_neuve):
    vue_neuve.regler_deformee(0)
    vue_neuve.mettre_a_jour()
    plaque = _plaque(vue_neuve)
    lues = numpy_support.vtk_to_numpy(plaque.entree.GetPoints().GetData())
    deplacement = _np(plaque.entree, "Displacement")
    montrees = numpy_support.vtk_to_numpy(plaque.preparee.GetPoints().GetData())
    assert np.allclose(montrees, lues - deplacement, atol=1e-4)
    # P12 : les données lues ne sont pas modifiées.
    assert not np.allclose(lues, montrees)


def test_deformee_amplifiee(vue_neuve):
    vue_neuve.regler_deformee(3)
    vue_neuve.mettre_a_jour()
    plaque = _plaque(vue_neuve)
    lues = numpy_support.vtk_to_numpy(plaque.entree.GetPoints().GetData())
    montrees = numpy_support.vtk_to_numpy(plaque.preparee.GetPoints().GetData())
    assert np.allclose(montrees, lues + 2 * _np(plaque.entree, "Displacement"), atol=1e-4)


def test_displacement_lu_seulement_si_utile(vue_neuve):
    vue_neuve.choisir_champ("point:Velocity")
    assert "Displacement" not in _noms(_plaque(vue_neuve).entree.GetPointData())
    vue_neuve.regler_deformee(2)
    assert "Displacement" in _noms(_plaque(vue_neuve).entree.GetPointData())
    vue_neuve.regler_deformee(1)
    assert "Displacement" not in _noms(_plaque(vue_neuve).entree.GetPointData())


def test_deformee_refusee_sans_displacement_ou_non_finie(vue_neuve, monkeypatch):
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.regler_deformee(float("nan"))
    monkeypatch.setattr(vue_neuve, "deformable", lambda: False)
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.regler_deformee(5)
    vue_neuve.regler_deformee(1)                      # 1 reste permis
    assert vue_neuve.facteur_deformee == 1.0


# Extrêmes (P16)

def test_extremes_sur_tout_le_volume(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.axe_coupe = "z"                         # la coupe ne change pas les extrêmes
    vue_neuve.mettre_a_jour()
    plaque = _plaque(vue_neuve)
    brutes = _np(plaque.entree, "Strs Intg Point111  _3D", "cellule")
    erosion = _np(plaque.entree, "Erosion_status", "cellule")
    attendues = v.valeurs_derivees(brutes[erosion != 0], v.TENSEUR_3D, "vm")
    extreme = next(e for e in vue_neuve.extremes_courants if e["piece"] == "Plate_1")
    assert extreme["max"] == pytest.approx(attendues.max())
    assert extreme["min"] == pytest.approx(attendues.min())
    numeros = _np(plaque.entree, "Element_ID", "cellule")[erosion != 0]
    assert extreme["id_max"] == int(numeros[np.argmax(attendues)])


def test_extremes_ignorent_les_pieces_masquees_et_sans_champ(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.montrer_piece("Plate_1", False)
    vue_neuve.mettre_a_jour()
    assert vue_neuve.extremes_courants == []         # seule la plaque a ce champ
    assert vue_neuve.extremes_globaux() == (None, None)


def test_reperes_min_max(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.montrer_extremes = True
    vue_neuve.mettre_a_jour()
    _, haut = vue_neuve.extremes_globaux()
    repere = vue_neuve._reperes["max"]
    assert repere.GetVisibility()
    assert list(repere.GetAttachmentPoint()) == pytest.approx(haut["position_max"])
    vue_neuve.montrer_extremes = False
    vue_neuve.placer_reperes()
    assert not repere.GetVisibility()


# Sonde (P14, P15)

def _element_de_la_plaque(vue):
    return int(_np(_plaque(vue).entree, "Element_ID", "cellule")[10])


def test_sonde_par_numero_d_element(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.mettre_a_jour()
    numero = _element_de_la_plaque(vue_neuve)
    mesure = vue_neuve.poser_sonde("Plate_1", element=numero)
    brutes = _np(_plaque(vue_neuve).entree, "Strs Intg Point111  _3D", "cellule")[10]
    assert mesure["trouvee"] and len(mesure["composantes"]) == 6
    assert mesure["valeur"] == pytest.approx(v.valeurs_derivees(brutes[None, :], v.TENSEUR_3D, "vm")[0])
    json.dumps(vue_neuve.resume())                     # toujours sérialisable


def test_sonde_suit_l_element_d_un_pas_a_l_autre(vue_neuve):
    vue_neuve.choisir_champ(TENSEUR)
    numero = _element_de_la_plaque(vue_neuve)
    vue_neuve.poser_sonde("Plate_1", element=numero)
    vue_neuve.choisir_pas(1)
    vue_neuve.mettre_a_jour()
    assert vue_neuve.mesure["element"] == numero and vue_neuve.mesure["trouvee"]


def test_sonde_refusee_sans_numero_ou_piece_inconnue(vue_neuve):
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.poser_sonde("Plate_1")
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.poser_sonde("Inconnue", element=1)


def test_sonde_element_absent(vue_neuve):
    """Cas limite : numéro qui n'existe pas, la sonde le dit sans planter."""
    mesure = vue_neuve.poser_sonde("Plate_1", element=-12345)
    assert not mesure["trouvee"] and mesure["valeur"] is None
    assert "introuvable" in v.texte_mesure(mesure)


def test_sonde_au_clic_au_centre_de_la_vue(vue_neuve):
    vue_neuve.fenetre.SetSize(400, 300)
    vue_neuve.mettre_a_jour()
    vue_neuve.recadrer()
    mesure = vue_neuve.sonder(200, 150)
    assert mesure is not None and mesure["trouvee"]
    assert mesure["element"] is not None and mesure["noeud"] is not None


def test_sonde_au_clic_dans_le_vide(vue_neuve):
    vue_neuve.fenetre.SetSize(400, 300)
    vue_neuve.mettre_a_jour()
    vue_neuve.recadrer()
    assert vue_neuve.sonder(1, 1) is None and vue_neuve.sonde is None


def test_sonde_tous_champs_relit_le_pas_complet(vue_neuve):
    vue_neuve.choisir_champ("point:Velocity")
    numero = _element_de_la_plaque(vue_neuve)
    vue_neuve.poser_sonde("Plate_1", element=numero)
    noms = {(c["lieu"], c["nom"]) for c in vue_neuve.sonde_tous_champs()}
    assert ("cellule", "Strs Intg Point111  _3D") in noms
    # Sans nœud désigné, aucun champ aux nœuds n'est donné.
    assert not any(lieu == "point" for lieu, _ in noms)


def test_effacer_sonde(vue_neuve):
    vue_neuve.poser_sonde("Plate_1", element=_element_de_la_plaque(vue_neuve))
    vue_neuve.mettre_a_jour()
    vue_neuve.effacer_sonde()
    assert vue_neuve.sonde is None and not vue_neuve._reperes["sonde"].GetVisibility()


# --- VERSION 1.5 : courbe de la sonde (P17) ---------------------------------------------

def test_courbe_sonde_composante_et_temps_affiches(vue_neuve):
    pytest.importorskip("h5py")
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.mettre_a_jour()
    mesure = vue_neuve.poser_sonde("Plate_1", element=_element_de_la_plaque(vue_neuve))
    vue_neuve.regler_temps(origine=0.5, echelle=10, unite="ms")
    courbe = vue_neuve.courbe_sonde()
    assert courbe["x"] == pytest.approx([-5.0, 5.0])
    assert courbe["y"][0] == pytest.approx(mesure["valeur"])     # Von Mises, comme la sonde
    assert "Von Mises" in courbe["libelle"] and courbe["lieu"] == "cellule"


def test_courbe_sonde_champ_aux_noeuds(vue_neuve):
    pytest.importorskip("h5py")
    vue_neuve.choisir_champ("point:Displacement")
    vue_neuve.mettre_a_jour()
    noeud = int(_np(_plaque(vue_neuve).entree, "NODE_ID")[3])
    vue_neuve.poser_sonde("Plate_1", noeud=noeud)
    courbe = vue_neuve.courbe_sonde()
    attendu = np.linalg.norm(_np(_plaque(vue_neuve).entree, "Displacement")[3])
    assert courbe["y"][0] == pytest.approx(attendu, rel=1e-5) and courbe["numero"] == noeud


def test_courbe_sonde_refusee(vue_neuve):
    """Cas limites : sans sonde, et sonde sans nœud pour un champ aux nœuds."""
    vue_neuve.choisir_champ("point:Velocity")
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.courbe_sonde()
    vue_neuve.poser_sonde("Plate_1", element=_element_de_la_plaque(vue_neuve))
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.courbe_sonde()


# --- VERSION 1.6 : échelle de couleur (P18), vues selon les axes (P19) -----------------

def test_palette_inversee_et_bandes(vue_neuve):
    vue_neuve.regler_couleurs(palette="gris", bandes=4)
    assert vue_neuve.table.GetNumberOfTableValues() == 4
    assert vue_neuve.table.GetTableValue(0)[:3] == pytest.approx((0, 0, 0))
    vue_neuve.regler_couleurs(inverser=True)
    assert vue_neuve.table.GetTableValue(0)[:3] == pytest.approx((1, 1, 1))
    vue_neuve.regler_couleurs(bandes=0)
    assert vue_neuve.table.GetNumberOfTableValues() == 256


def test_couleurs_ne_changent_pas_les_valeurs(vue_neuve):
    """P18 : seules les couleurs changent, pas les extrêmes ni la plage."""
    vue_neuve.choisir_champ(TENSEUR)
    vue_neuve.mettre_a_jour()
    avant = (vue_neuve.plage, [dict(e) for e in vue_neuve.extremes_courants])
    vue_neuve.regler_couleurs(palette="viridis", bandes=8, gris_hors_plage=True)
    vue_neuve.mettre_a_jour()
    assert (vue_neuve.plage, vue_neuve.extremes_courants) == avant


def test_gris_hors_plage(vue_neuve):
    vue_neuve.regler_couleurs(gris_hors_plage=True)
    assert vue_neuve.table.GetUseAboveRangeColor() and vue_neuve.table.GetUseBelowRangeColor()


def test_log_refuse_si_plage_non_positive(vue_neuve):
    """Cas limite : bas de plage <= 0, la table reste linéaire avec un message."""
    vue_neuve.plage_figee = (-1.0, 10.0)
    vue_neuve.regler_couleurs(log=True)
    vue_neuve.mettre_a_jour()
    assert vue_neuve.table.GetScale() == 0 and vue_neuve.message_couleurs
    vue_neuve.plage_figee = (1.0, 1000.0)
    vue_neuve.mettre_a_jour()
    assert vue_neuve.table.GetScale() == 1 and not vue_neuve.message_couleurs


def test_reglages_de_couleur_invalides(vue_neuve):
    for kwargs in ({"palette": "inconnue"}, {"bandes": -1}, {"bandes": 65}):
        with pytest.raises(v.ErreurVue3D):
            vue_neuve.regler_couleurs(**kwargs)
    for kwargs in ({"nombre": 1}, {"notation": "romaine"}, {"chiffres": 0}):
        with pytest.raises(v.ErreurVue3D):
            vue_neuve.regler_etiquettes(**kwargs)


def test_format_et_etiquettes_de_la_barre(vue_incrustee):
    vue_incrustee.regler_etiquettes(nombre=7, notation="scientifique", chiffres=2)
    assert vue_incrustee.barre.GetLabelFormat() == "%-.2e"
    assert vue_incrustee.barre.GetNumberOfLabels() == 7
    vue_incrustee.regler_couleurs(bandes=10)
    assert vue_incrustee.barre.GetNumberOfLabels() == 11          # une par limite de bande
    vue_incrustee.regler_etiquettes(notation="decimale", chiffres=1)
    assert vue_incrustee.barre.GetLabelFormat() == "%-.1f"


@pytest.mark.parametrize("direction", ["+x", "-y", "+z", "iso"])
def test_orienter(vue_neuve, direction):
    vue_neuve.mettre_a_jour()
    vue_neuve.orienter(direction)
    camera = vue_neuve.renderer.GetActiveCamera()
    visee = np.array(camera.GetFocalPoint()) - np.array(camera.GetPosition())
    attendue = np.array(v.ORIENTATIONS[direction][0], dtype=float)
    assert np.allclose(visee / np.linalg.norm(visee), attendue / np.linalg.norm(attendue), atol=1e-6)


def test_orientation_inconnue(vue_neuve):
    with pytest.raises(v.ErreurVue3D):
        vue_neuve.orienter("haut")


def test_couleur_des_pieces_sans_champ(vue_neuve):
    """P20 : une couleur par pièce, dans l'ordre du fichier ; nom inconnu = gris
    (cas limite) ; avec un champ absent d'une pièce, P4 garde le gris."""
    noms = vue_neuve.noms_pieces()
    assert vue_neuve.couleur_piece(noms[0]) == v.COULEURS_PIECES[0]
    assert vue_neuve.couleur_piece(noms[1]) == v.COULEURS_PIECES[1]
    assert vue_neuve.couleur_piece("pas une pièce") == v.GRIS
    vue_neuve.choisir_champ("")
    vue_neuve.mettre_a_jour()
    couleurs = {p.nom: p.acteur.GetProperty().GetColor() for p in vue_neuve.pieces if p.acteur}
    assert couleurs[noms[0]] == pytest.approx(v.COULEURS_PIECES[0])
