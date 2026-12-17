# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17 : lot 5 de la vue 3D ; page Modèle séparée)
================================================================================
Tests de vue3d/hub_modele (MO1–MO6) et de l'onglet « modèle » du bureau
(bureau/hub_gui_modele, GM1–GM6 ; U21 de hub_gui_vue3d). Fenêtre VTK hors
écran ; le clic est vérifié par un vrai Render() hors écran quand il est
possible, sinon par selectionner(). Ignoré sans VTK.
================================================================================
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

pytest.importorskip("vtkmodules.vtkRenderingCore")

from vue3d import hub_modele as hm  # noqa: E402
from vue3d.hub_maillage import ErreurMaillage  # noqa: E402
from vue3d.hub_vue3d import ID_ELEMENT, ID_NOEUD, ErreurVue3D  # noqa: E402

__version__ = "1.0"

RACINE = Path(__file__).resolve().parents[1]
STARTER = RACINE / "exemples" / "Exemple SimulHub" / "Etude 1" / "modele" / "bille_0000.rad"


def _i(*valeurs) -> str:
    return "".join(f"{v:>10}" for v in valeurs)


@pytest.fixture
def cube(tmp_path):
    """Deux pièces : un cube (/BRICK) et un triangle (/SH3N), un groupe."""
    noeuds = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    lignes = ["/PART/1", "Cube", _i(0, 0), "/PART/2", "Peau", _i(0, 0), "/NODE"]
    lignes += [f"{i:>10}{x:>20}{y:>20}{z:>20}" for i, (x, y, z) in enumerate(noeuds, start=11)]
    lignes += ["/BRICK/1", _i(5, 11, 12, 13, 14, 15, 16, 17, 18),
               "/SH3N/2", _i(6, 11, 12, 13), _i(7, 11, 12, 99),
               "/GRNOD/NODE/3", "Coins", _i(11, 18), "/GRNOD/BOX/4", "Boîte", _i(1)]
    chemin = tmp_path / "cube_0000.rad"
    chemin.write_text("\n".join(lignes) + "\n", encoding="latin-1")
    return chemin


@pytest.fixture
def vue(cube):
    vue = hm.VueModele(hors_ecran=True, incrustations=True)
    vue.ouvrir(cube)
    return vue


def test_ouvrir_une_piece_un_acteur(vue):
    """MO2, MO3 : un acteur par pièce, nœuds partagés, numéros du fichier."""
    assert sorted(vue.pieces_modele) == [1, 2]
    grille = vue.pieces_modele[1].grille
    assert grille.GetPoints() is vue.pieces_modele[2].grille.GetPoints()
    assert grille.GetNumberOfCells() == 1
    assert grille.GetCellData().GetArray(ID_ELEMENT).GetValue(0) == 5
    assert grille.GetPointData().GetArray(ID_NOEUD).GetValue(0) == 11
    assert vue.couleur_piece(1) != vue.couleur_piece(2)
    assert vue.couleur_piece(1) == hm.couleur_hex(hm.COULEURS_PIECES[0])


def test_element_a_noeud_absent_compte(vue):
    """MO4 : l'élément 7 cite le nœud 99 absent : non affiché, signalé."""
    assert vue.ecartes == 1
    assert vue.pieces_modele[2].grille.GetNumberOfCells() == 1
    assert any("nœud absent" in a for a in vue.resume()["avertissements"])


def test_groupes_caches_et_type_non_lu(vue):
    """MO5 : groupes cachés à l'ouverture ; un type non lu ne se montre pas."""
    resume = vue.resume()
    assert [(g["numero"], g["lu"], g["visible"]) for g in resume["groupes"]] == [(3, True, False), (4, False, False)]
    vue.montrer_groupe(3, True)
    vue.mettre_a_jour()
    assert vue.groupes_modele[3].acteur.GetVisibility() == 1
    with pytest.raises(ErreurVue3D):
        vue.montrer_groupe(4, True)


def test_reglages_sans_recalcul(vue):
    """MO6 : cacher une pièce, les arêtes : seuls les acteurs changent."""
    surface = vue.pieces_modele[1].mapper.GetInput()
    vue.montrer_piece(1, False)
    vue.regler_aretes(False)
    vue.mettre_a_jour()
    assert vue.pieces_modele[1].acteur.GetVisibility() == 0
    assert vue.pieces_modele[2].acteur.GetProperty().GetEdgeVisibility() == 0
    assert vue.pieces_modele[1].mapper.GetInput() is surface
    assert vue.resume()["pieces"][0]["visible"] is False


def test_selectionner_donne_piece_et_carte(vue):
    selection = vue.selectionner(1, 5, 11, [0.0, 0.0, 0.0])
    assert (selection["nom_piece"], selection["carte"], selection["noeud"]) == ("Cube", "/BRICK", 11)
    assert "élément 5" in hm.texte_selection(selection)
    vue.effacer_selection()
    assert vue.resume()["selection"] is None


def test_clic_reel_hors_ecran(vue):
    """Un clic au centre de la vue de face tombe sur le cube."""
    vue.fenetre.SetSize(300, 300)
    vue.montrer_piece(2, False)
    vue.mettre_a_jour()
    vue.orienter("+y")
    try:
        vue.fenetre.Render()
    except Exception:  # noqa: BLE001 — pas d'OpenGL hors écran sur ce poste
        pytest.skip("rendu hors écran indisponible")
    selection = vue.sonder(150, 150)
    if selection is None:
        pytest.skip("rendu hors écran sans profondeur sur ce poste")
    assert selection["piece"] == 1 and selection["element"] == 5
    assert selection["noeud"] in range(11, 19)


def test_ouvrir_un_fichier_sans_noeud_leve(tmp_path):
    chemin = tmp_path / "c_0001.rad"
    chemin.write_text("/RUN/c/1\n", encoding="latin-1")
    with pytest.raises(ErreurMaillage):
        hm.VueModele().ouvrir(chemin)


# --- onglet du bureau -------------------------------------------------------------

@pytest.fixture
def page():
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication, QMessageBox, QWidget
    from vtkmodules.vtkRenderingCore import vtkRenderWindow
    from bureau import hub_gui_vue3d as g

    QApplication.instance() or QApplication([])
    rendus = []

    def fabrique():
        fenetre = vtkRenderWindow()
        fenetre.SetOffScreenRendering(1)
        return g.ZoneRendu(widget=QWidget(), fenetre=fenetre, rendre=lambda: rendus.append(1),
                           fermer=lambda: None)

    from bureau.hub_gui_modele import PageModele
    page = PageModele()
    page.fabrique_zone = fabrique
    page.messages = []
    original = QMessageBox.warning
    QMessageBox.warning = staticmethod(lambda *a, **_k: page.messages.append(a[1:3]) or QMessageBox.Ok)
    page.rendus = rendus
    yield page
    QMessageBox.warning = original
    page.fermer_tout()
    page.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def test_page_modele_refuse_un_resultat(page, tmp_path):
    """GM6 : la page Modèle n'ouvre pas un .vtkhdf, et le dit."""
    assert page.ouvrir(tmp_path / "calcul.vtkhdf") is None
    assert page.nombre() == 0
    assert "Vue 3D" in page.messages[-1][1]


def test_page_resultats_refuse_un_modele(page, cube):
    """U21 : la page Vue 3D n'ouvre pas un .rad, et nomme la page Modèle."""
    from bureau.hub_gui_vue3d import PageVue3D
    resultats = PageVue3D()
    try:
        assert resultats.ouvrir(cube) is None and resultats.nombre() == 0
        assert "page Modèle" in page.messages[-1][1]
    finally:
        resultats.deleteLater()


def test_page_ouvre_un_rad_en_onglet_modele(page, cube):
    """GM6 : .rad -> onglet « modèle » ; même fichier jamais ouvert deux fois (U5)."""
    from bureau.hub_gui_modele import OngletModele
    onglet = page.ouvrir(cube)
    assert isinstance(onglet, OngletModele)
    assert page.ouvrir(cube) is onglet and page.nombre() == 1
    assert onglet.racine_pieces.childCount() == 2
    assert onglet.racine_groupes.childCount() == 2
    assert not onglet.racine_groupes.child(1).flags() & onglet.racine_groupes.child(1).flags().ItemIsEnabled
    assert "Cube" in onglet.racine_pieces.child(0).text(0)


def test_onglet_cocher_isoler_et_selection(page, cube):
    from PySide6.QtCore import Qt
    onglet = page.ouvrir(cube)
    onglet.racine_groupes.child(0).setCheckState(0, Qt.Checked)
    assert onglet.vue.groupes_modele[3].visible is True
    onglet.isoler_piece(2)
    assert [p.visible for p in onglet.vue.pieces_modele.values()] == [False, True]
    onglet.isoler_piece(None)
    assert all(p.visible for p in onglet.vue.pieces_modele.values())
    onglet.arbre.setCurrentItem(onglet.racine_pieces.child(0))
    assert "Pièce 1 : Cube" in onglet.etiquette_selection.text()
    assert onglet.bouton_effacer.isEnabled()
    onglet.effacer_selection()
    assert not onglet.bouton_effacer.isEnabled()
    assert "1 élément(s) citent un nœud absent" in onglet.etiquette_modele.text()


def test_page_fichier_sans_noeud_message(page, tmp_path):
    chemin = tmp_path / "c_0001.rad"
    chemin.write_text("/RUN/c/1\n", encoding="latin-1")
    assert page.ouvrir(chemin) is None
    assert page.nombre() == 0
    assert "Aucun nœud" in page.messages[-1][1]


def test_onglet_capture_png_jamais_par_dessus(page, cube, tmp_path, monkeypatch):
    """GM2 : la capture n'écrase jamais un fichier existant."""
    from PySide6.QtWidgets import QFileDialog
    onglet = page.ouvrir(cube)
    cible = tmp_path / "deja.png"
    cible.write_bytes(b"x")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(cible), ""))
    assert onglet.exporter_png() is None
    assert cible.read_bytes() == b"x"
    assert "écrase jamais" in page.messages[-1][1]


@pytest.mark.skipif(not STARTER.is_file(), reason="exemple absent")
def test_bille_s_ouvre(page):
    onglet = page.ouvrir(STARTER)
    resume = onglet.vue.resume()
    assert resume["noeuds"] == 18334 and resume["elements"] == 13917
    assert [p["nom_materiau"] for p in resume["pieces"]] == ["S235", "PU 60ShA"]
