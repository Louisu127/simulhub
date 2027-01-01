# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_modele.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.9 (2026-12-25 : « bille » lue dans jeux_essai/) ; 1.8 (2026-12-19 : lot M0 du chantier mailleur, face entière, MO11, GM17) ;
          1.7 (2026-12-19 : lot 7, sélection à la souris, GM16, MO7–MO10) ;
          1.6 (2026-12-19 : lot 7, conditions GM15, BD1–BD3) ;
          1.5 (2026-12-19 : agencement par type, GM14) ;
          1.4 (2026-12-19 : bibliothèques modifiables, GM13, BL1–BL2, BK8–BK9) ;
          1.3 (2026-12-18 : lot 6c, contacts GM12, BC1–BC3) ;
          1.2 (2026-12-18 : lot 6b, matériau de la bibliothèque GM11, BM1–BM3) ;
          1.1 (2026-12-18 : lot 6a, panneau d'édition GM7–GM10) ; 1.0 (2026-12-17 : lot 5 de la vue 3D ; page Modèle séparée)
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

__version__ = "1.9"

RACINE = Path(__file__).resolve().parents[1]
STARTER = RACINE / "jeux_essai" / "bille" / "bille_0000.rad"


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


def test_noeuds_dans_un_cadre_traversant_et_pieces_cachees(vue):
    """MO7 : le cadre prend aussi les nœuds de derrière ; une pièce cachée ne
    donne plus ses nœuds propres."""
    vue.fenetre.SetSize(300, 300)
    vue.mettre_a_jour()
    vue.orienter("+y")
    try:
        vue.fenetre.Render()
    except Exception:  # noqa: BLE001
        pytest.skip("rendu hors écran indisponible")
    assert vue.noeuds_dans_cadre(0, 0, 300, 300) == set(range(11, 19))
    ecran = vue.projeter(__import__("numpy").array([0, 6]))         # nœuds 11 et 17
    x, y = ecran[0]
    assert vue.noeuds_dans_cadre(x + 3, y + 3, x - 3, y - 3) >= {11}   # coins dans le désordre
    assert 17 not in vue.noeuds_dans_cadre(x + 3, y + 3, x - 3, y - 3)
    vue.montrer_piece(1, False)
    assert vue.noeuds_dans_cadre(0, 0, 300, 300) == {11, 12, 13}     # le triangle seul


def test_face_d_un_element_orientee_vers_l_exterieur(vue):
    """MO8, MO9 : face la plus proche du point, normale sortante ; coque telle
    quelle ; élément inconnu = None (cas limite)."""
    import numpy as np
    face = vue.face_d_element(1, 5, (0.5, 0.0, 0.5))                # face y = 0
    assert set(face) == {11, 12, 15, 16}
    rangs = vue.maillage.rangs()
    normale = hm._normale(vue.maillage.coordonnees[[rangs[n] for n in face]])
    assert np.dot(normale, (0, -1, 0)) > 0
    face_haut = vue.face_d_element(1, 5, (0.5, 0.5, 1.0))
    assert set(face_haut) == {15, 16, 17, 18}
    assert np.dot(hm._normale(vue.maillage.coordonnees[[rangs[n] for n in face_haut]]), (0, 0, 1)) > 0
    assert vue.face_d_element(2, 6, (0.2, 0.2, 0.0)) == (11, 12, 13)
    assert vue.face_d_element(2, 7, (0, 0, 0)) is None               # écarté (nœud absent)
    vue.montrer_choix({11, 12, 999}, [face, (11, 12, 999)])          # inconnus ignorés
    assert len(vue._acteurs_choix) == 2
    vue.montrer_choix((), ())
    assert vue._acteurs_choix == []


def test_face_sous_un_clic_reel(vue):
    vue.fenetre.SetSize(300, 300)
    vue.montrer_piece(2, False)
    vue.mettre_a_jour()
    vue.orienter("+y")
    try:
        vue.fenetre.Render()
    except Exception:  # noqa: BLE001
        pytest.skip("rendu hors écran indisponible")
    face = vue.face_sous(150, 150)
    if face is None:
        pytest.skip("rendu hors écran sans profondeur sur ce poste")
    assert face["element"] == 5 and len(face["noeuds"]) == 4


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


@pytest.mark.skipif(not STARTER.is_file(), reason="jeu d'essai absent")
def test_bille_s_ouvre(page):
    onglet = page.ouvrir(STARTER)
    resume = onglet.vue.resume()
    assert resume["noeuds"] == 18334 and resume["elements"] == 13917
    assert [p["nom_materiau"] for p in resume["pieces"]] == ["S235", "PU 60ShA"]


# =============================================================================
# 1.1 : lot 6a, panneau d'édition (GM7–GM10)
# =============================================================================

@pytest.fixture
def bille(tmp_path):
    """Copie du starter « bille » : le jeu d'essai n'est jamais modifié."""
    import shutil
    if not STARTER.is_file():
        pytest.skip("jeu d'essai absent")
    chemin = tmp_path / "bille_0000.rad"
    shutil.copy2(STARTER, chemin)
    return chemin


def _choisir_piece(onglet, numero):
    for rang in range(onglet.racine_pieces.childCount()):
        ligne = onglet.racine_pieces.child(rang)
        if ligne.data(0, 256)[1] == numero:            # Qt.UserRole
            onglet.arbre.setCurrentItem(ligne)
            return
    raise AssertionError(numero)


def test_inp_sans_panneau_d_edition(page, tmp_path):
    inp = tmp_path / "m.inp"
    inp.write_text("*NODE\n1, 0, 0, 0\n2, 1, 0, 0\n3, 0, 1, 0\n4, 0, 0, 1\n"
                   "*ELEMENT, TYPE=C3D4, ELSET=P\n1, 1, 2, 3, 4\n", encoding="latin-1")
    onglet = page.ouvrir(inp)
    assert onglet.edition is None


def test_changer_le_materiau_puis_enregistrer(page, bille, monkeypatch):
    from radcoeur import rad_edition
    from vue3d.hub_maillage import lire_modele
    avant = bille.read_bytes()
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    assert "Pas encore d'original" in panneau.etiquette_copie.text()
    assert not panneau.bouton_enregistrer.isEnabled()
    _choisir_piece(onglet, 1)
    assert panneau.piece == 1 and panneau.listes["materiau"].isEnabled()
    liste = panneau.listes["materiau"]
    liste.setCurrentIndex(liste.findData(1))                # OGDEN au lieu d'ELAST
    assert len(panneau.attente) == 1 and panneau.bouton_enregistrer.isEnabled()
    assert "Ligne 39" in panneau.texte_apercu()
    # GM8 : refus de la confirmation = rien d'écrit.
    monkeypatch.setattr(panneau, "confirmer", lambda *a: False)
    assert panneau.enregistrer() is None and bille.read_bytes() == avant
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    sauvegarde = panneau.enregistrer()
    assert sauvegarde.read_bytes() == avant
    assert lire_modele(bille).pieces[1].materiau == 1
    assert panneau.attente == [] and panneau.piece == 1      # pièce gardée au rechargement
    assert rad_edition.chemin_original(bille).read_bytes() == avant
    assert "modifiée depuis la conversion" in panneau.etiquette_copie.text()
    assert not panneau.bouton_original.isHidden()


def test_conflit_propose_de_recharger(page, bille, monkeypatch):
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    _choisir_piece(onglet, 2)
    assert panneau.choisir("propriete", 1)
    bille.write_bytes(bille.read_bytes() + b"#\n")           # RadEdit a écrit entre-temps
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    questions = []
    monkeypatch.setattr(panneau, "demander", lambda *a: questions.append(a) or True)
    assert panneau.enregistrer() is None
    assert questions and panneau.attente == []               # GM9 : relu
    assert not (bille.parent / "_radedit").exists()


def test_reprendre_l_original(page, bille, monkeypatch):
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    _choisir_piece(onglet, 1)
    panneau.choisir("materiau", 1)
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    panneau.enregistrer()
    monkeypatch.setattr(panneau, "demander", lambda *a: True)
    panneau.reprendre_original()
    from radcoeur import rad_edition
    assert rad_edition.etat_copie(bille) == rad_edition.IDENTIQUE
    assert panneau.bouton_original.isHidden()
    assert panneau.modele.pieces[1].materiau == 2


# =============================================================================
# 1.2 : lot 6b, matériau de la bibliothèque (GM11, BM1–BM3)
# =============================================================================
# Pas de .cfg dans le dépôt : catalogue et matériau d'essai des tests de
# RadEdit, chargés par importlib sous un nom propre.

def _module_d_essai(nom: str):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        f"_essai_modele_{nom}", RACINE / "outils" / "RadEdit" / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ressources_essai():
    from radcoeur.rad_ressources import Ressources
    materiaux = _module_d_essai("test_rad_materiaux")
    unites = _module_d_essai("test_rad_unites")
    catalogue = materiaux.catalogue()
    carte = unites.catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    return Ressources(catalogue=catalogue, schema=materiaux.SCHEMA, materiaux=[materiaux.acier()])


def _accepter(boite) -> bool:
    boite.accept()
    return boite.ajout is not None


def test_materiau_de_la_bibliotheque_ajoute_et_affecte(page, bille, monkeypatch, ressources_essai):
    from vue3d.hub_maillage import lire_modele
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = ressources_essai
    _choisir_piece(onglet, 1)
    monkeypatch.setattr(panneau, "executer", _accepter)
    assert panneau.ouvrir_bibliotheque()
    ajout, affectation = panneau.attente
    assert ajout.id_materiau == 3 and affectation.nouveau == 3
    assert panneau.listes["materiau"].currentData() == 3
    assert "Ajout du matériau 3" in panneau.liste_attente.item(0).text()
    assert "ajoutées (avant /END)" in panneau.texte_apercu()
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    panneau.enregistrer()
    relu = lire_modele(bille)
    assert relu.pieces[1].materiau == 3
    assert 3 in panneau.modele.materiaux


def test_annuler_l_ajout_retire_l_affectation(page, bille, monkeypatch, ressources_essai):
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = ressources_essai
    _choisir_piece(onglet, 2)
    monkeypatch.setattr(panneau, "executer", _accepter)
    panneau.ouvrir_bibliotheque()
    panneau.liste_attente.setCurrentRow(0)
    panneau.annuler_choisie()
    assert panneau.attente == [] and not panneau.bouton_enregistrer.isEnabled()


def test_bibliotheque_indisponible_motif_affiche(page, bille):
    from radcoeur.rad_ressources import Ressources
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = Ressources(motif_materiaux="Catalogue des cartes indisponible : essai")
    assert not panneau.ouvrir_bibliotheque()
    assert "indisponible" in panneau.etiquette_etat.text()


def test_boite_sans_unites_lisibles_refuse(page, tmp_path, ressources_essai):
    """Cas limite (BM3) : sans /BEGIN, bouton Ajouter grisé, motif affiché."""
    from PySide6.QtWidgets import QDialogButtonBox
    from bureau.hub_gui_materiau import BoiteMateriauBibliotheque
    from radcoeur import rad_edition
    chemin = tmp_path / "inclus.rad"
    chemin.write_text("/MAT/ELAST/2\nacier\n/PART/1\nmur\n         1         2\n",
                      encoding="latin-1")
    modele = rad_edition.ModeleEditable.ouvrir(chemin)
    boite = BoiteMateriauBibliotheque(ressources_essai, modele, [], 1)
    assert not boite.boutons.button(QDialogButtonBox.Ok).isEnabled()
    assert "BEGIN" in boite.etiquette_unites.text()
    boite.accept()
    assert boite.ajout is None


# =============================================================================
# 1.3 : lot 6c, contacts (GM12, BC1–BC3)
# =============================================================================

@pytest.fixture(scope="module")
def ressources_contacts():
    from radcoeur import rad_contacts, rad_materiaux
    from radcoeur.rad_ressources import Ressources
    contacts = _module_d_essai("test_rad_contacts")
    unites = _module_d_essai("test_rad_unites")
    catalogue = contacts.catalogue()
    carte = unites.catalogue_begin().cartes["BEGIN"]
    catalogue.cartes["BEGIN"] = carte
    catalogue._par_alias["BEGIN"] = carte
    catalogue._par_famille[("CARDS", "BEGIN")] = carte
    bases = type("Bases", (), {"base_id_surf": 100, "base_id_grnod": 1000, "base_id_inter": 200})
    reglages = type("Reglages", (), {"contacts": bases})
    return Ressources(reglages=reglages, catalogue=catalogue,
                      schema=rad_materiaux.charger_schema(),
                      contacts=rad_contacts.Bibliotheque(contacts=[contacts.balistique()]))


def test_contacts_existants_de_la_piece(page, bille):
    onglet = page.ouvrir(bille)
    _choisir_piece(onglet, 2)
    texte = onglet.edition.etiquette_contacts.text()
    assert "/SURF/PART/EXT/101" in texte and "/INTER/TYPE25/202" in texte
    _choisir_piece(onglet, 1)
    assert "/SURF/PART/EXT/102" in onglet.edition.etiquette_contacts.text()


def test_contact_de_la_bibliotheque_ajoute_puis_enregistre(page, bille, monkeypatch,
                                                           ressources_contacts):
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.fournir_ressources = lambda: ressources_contacts      # premier chargement
    _choisir_piece(onglet, 2)
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialogButtonBox

    def remplir(boite):
        assert boite.listes_pieces["projectile"].item(1).checkState() == Qt.Checked   # BC3
        assert not boite.boutons.button(QDialogButtonBox.Ok).isEnabled()                # cible vide
        boite.cocher("cible", [1])
        boite.definir_valeur("frottement", "0.3")
        boite.accept()
        return boite.ajout is not None

    monkeypatch.setattr(panneau, "executer", remplir)
    assert panneau.ouvrir_contacts()
    ajout, = panneau.attente
    assert ajout.ids_de("SURF") == (103, 104) and ajout.ids_de("INTER") == (201, 203, 204)
    assert "Balistique" in panneau.liste_attente.item(0).text()
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    panneau.enregistrer()
    assert "/INTER/TYPE19/201" in panneau.etiquette_contacts.text()


def test_contacts_indisponibles_motif_affiche(page, bille):
    from radcoeur.rad_ressources import Ressources
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = Ressources(motif_contacts="La bibliothèque de contacts est vide (essai).")
    assert not panneau.ouvrir_contacts()
    assert "contacts est vide" in panneau.etiquette_etat.text()


# =============================================================================
# 1.4 : bibliothèques modifiables depuis la page (GM13 ; BL1–BL2, BK8–BK9)
# =============================================================================

@pytest.fixture
def ressources_bibliotheques(tmp_path, monkeypatch):
    """Ressources dont les deux bibliothèques sont de vrais fichiers de tmp_path.

    relire_bibliotheque (RS4) est neutralisée : ces réglages factices n'ont pas
    de schéma à relire ; on vérifie seulement qu'elle est appelée.
    """
    from types import SimpleNamespace
    from radcoeur import rad_contacts, rad_materiaux, rad_ressources
    from radcoeur.rad_ressources import Ressources
    materiaux = _module_d_essai("test_rad_materiaux")
    contacts = _module_d_essai("test_rad_contacts")
    chemin_mat = tmp_path / "rad_materiaux.json"
    chemin_con = tmp_path / "rad_contacts.json"
    rad_materiaux.enregistrer_bibliotheque([materiaux.acier()], chemin_mat)
    rad_contacts.enregistrer(rad_contacts.Bibliotheque(contacts=[contacts.balistique()]),
                             chemin_con)
    reglages = SimpleNamespace(
        contacts=SimpleNamespace(base_id_surf=100, base_id_grnod=1000, base_id_inter=200,
                                 mots_cles_groupes=("/SURF/PART/EXT", "/GRNOD/PART")),
        police="Courier New", taille_police=10, unites_par_defaut=("Mg", "mm", "s"))
    ressources = Ressources(reglages=reglages, catalogue=contacts.catalogue(),
                            schema=materiaux.SCHEMA, materiaux=[],
                            chemin_bibliotheque=chemin_mat, chemin_contacts=chemin_con,
                            contacts=rad_contacts.Bibliotheque(),
                            motif_materiaux="vide", motif_contacts="vide")
    relectures = []
    monkeypatch.setattr(rad_ressources, "relire_bibliotheque", relectures.append)
    ressources.relectures = relectures
    return ressources


def test_gerer_materiaux_relit_le_disque_et_enregistre(page, bille, monkeypatch,
                                                       ressources_bibliotheques):
    """GM13 + BL2 : l'éditeur part du FICHIER, même si les ressources sont vides."""
    from radcoeur import rad_materiaux
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = ressources_bibliotheques
    vus = {}

    def editer(boite):
        vus["noms"] = [m.nom for m in boite.materiaux]
        vus["dossier"] = boite.fenetre.dossier_echange()
        copie = boite.materiaux[0].__class__(**{**boite.materiaux[0].__dict__})
        copie.nom = "Acier bis"
        boite.materiaux.append(copie)
        boite.courant = None                     # pas de fiche à relire
        vus["enregistre"] = boite.enregistrer()
        return False

    monkeypatch.setattr(panneau, "executer", editer)
    assert panneau.gerer_materiaux()
    assert vus["noms"] == [ressources_bibliotheques.materiaux[0].nom]   # relu (BL2)
    assert vus["dossier"] == str(bille.parent)
    assert vus["enregistre"]
    relus, _ = rad_materiaux.charger_bibliotheque(
        ressources_bibliotheques.schema, ressources_bibliotheques.chemin_bibliotheque)
    assert "Acier bis" in [m.nom for m in relus]
    assert ressources_bibliotheques.relectures                            # RS4 après fermeture
    assert bille.read_bytes() == STARTER.read_bytes()                     # le .rad n'est pas touché


def test_gerer_materiaux_refuse_si_le_fichier_a_change(page, bille, monkeypatch,
                                                       ressources_bibliotheques):
    """BL2, cas limite : RadEdit a écrit entre-temps ; rien n'est écrasé."""
    from radcoeur import rad_materiaux
    from bureau import hub_bib_materiaux
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = ressources_bibliotheques
    avertissements = []
    monkeypatch.setattr(hub_bib_materiaux.QMessageBox, "warning",
                        lambda _p, titre, texte: avertissements.append(texte))
    chemin = ressources_bibliotheques.chemin_bibliotheque

    def editer(boite):
        rad_materiaux.enregistrer_bibliotheque([], chemin)               # « l'autre » éditeur
        boite.courant = None
        assert not boite.enregistrer()
        boite.modifie = False
        return False

    monkeypatch.setattr(panneau, "executer", editer)
    panneau.gerer_materiaux()
    assert avertissements and "modifiée ailleurs" in avertissements[0]
    relus, _ = rad_materiaux.charger_bibliotheque(ressources_bibliotheques.schema, chemin)
    assert relus == []


def test_gerer_contacts_relit_le_disque_et_refuse_un_conflit(page, bille, monkeypatch,
                                                             ressources_bibliotheques):
    """GM13 + BK8 + BK9 : bibliothèque relue, unités du .rad, conflit refusé."""
    from radcoeur import rad_contacts
    from bureau import hub_bib_contacts
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = ressources_bibliotheques
    avertissements = []
    monkeypatch.setattr(hub_bib_contacts.QMessageBox, "warning",
                        lambda _p, titre, texte: avertissements.append(texte))
    vus = {}

    def editer(boite):
        vus["noms"] = [c.nom for c in boite.bibliotheque.contacts]
        vus["deck"] = boite.fenetre.texte_deck()
        vus["premier"] = boite.enregistrer()                            # rien n'a changé
        rad_contacts.enregistrer(rad_contacts.Bibliotheque(), boite.fenetre.chemin_contacts)
        vus["second"] = boite.enregistrer()
        boite.modifie = False
        return False

    monkeypatch.setattr(panneau, "executer", editer)
    assert panneau.gerer_contacts()
    assert vus["noms"] == ["Balistique"]
    assert "/BEGIN" in vus["deck"]
    assert vus["premier"] and not vus["second"]
    assert avertissements and "modifiée ailleurs" in avertissements[-1]


def test_gerer_sans_schema_motif_affiche(page, bille):
    """Cas limite : sans schéma ni catalogue, les deux éditeurs refusent avec le motif."""
    from radcoeur.rad_ressources import Ressources
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    panneau.ressources = Ressources(motif_materiaux="Schéma des lois de matériaux invalide : x",
                                    motif_contacts="Section [contacts] absente")
    assert not panneau.gerer_materiaux()
    assert "Schéma" in panneau.etiquette_etat.text()
    assert not panneau.gerer_contacts()
    assert "[contacts]" in panneau.etiquette_etat.text()


# =============================================================================
# 1.5 : agencement façon PrePoMax (GM14)
# =============================================================================

def _ligne(onglet, genre, valeur):
    from bureau.hub_gui_modele import ROLE
    for rang in range(onglet.arbre.topLevelItemCount()):
        racine = onglet.arbre.topLevelItem(rang)
        if racine.data(0, ROLE) == (genre, valeur):
            return racine
        for enfant in range(racine.childCount()):
            if racine.child(enfant).data(0, ROLE) == (genre, valeur):
                return racine.child(enfant)
    raise AssertionError((genre, valeur))


def test_arbre_par_type_et_fiche_d_une_carte(page, bille):
    from PySide6.QtCore import Qt
    from bureau.hub_gui_modele import CARTE, RUBRIQUE
    onglet = page.ouvrir(bille)
    assert _ligne(onglet, RUBRIQUE, "conditions_limites").text(1) == "1"
    assert _ligne(onglet, RUBRIQUE, "surfaces").childCount() == 2
    materiaux = _ligne(onglet, RUBRIQUE, "materiaux")
    onglet.arbre.setCurrentItem(materiaux.child(0))                 # /MAT/OGDEN/1
    assert not onglet.fiche_carte.isHidden() and onglet.edition.isHidden()
    assert onglet.texte_carte.toPlainText().startswith("/MAT/OGDEN/1")
    assert "pièce 2" in onglet.etiquette_utilise.text()
    onglet.bouton_fiche.click()                                      # montrer ces pièces
    assert onglet.racine_pieces.child(0).checkState(0) == Qt.Unchecked
    assert onglet.racine_pieces.child(1).checkState(0) == Qt.Checked
    debut = materiaux.child(0).data(0, 256)[1]
    libelles = [l for l, _ in onglet.actions_menu((CARTE, debut))]
    assert "Ajouter depuis la bibliothèque…" in libelles
    assert "Montrer seulement les pièces qui l'utilisent" in libelles


def test_piece_choisie_montre_l_edition_et_attente_toujours_visible(page, bille):
    onglet = page.ouvrir(bille)
    zone = onglet.edition.zone_attente
    assert zone.parent() is onglet and not zone.isHidden()
    _choisir_piece(onglet, 1)
    assert not onglet.edition.isHidden() and onglet.fiche_carte.isHidden()
    assert not zone.isHidden()


def test_filtre_et_bibliotheque_au_double_clic(page, bille, monkeypatch):
    from bureau.hub_gui_modele import BIBLIOTHEQUE, RUBRIQUE
    onglet = page.ouvrir(bille)
    onglet.filtre.setText("ogden")
    materiaux = _ligne(onglet, RUBRIQUE, "materiaux")
    assert not materiaux.isHidden() and materiaux.child(1).isHidden()
    assert _ligne(onglet, RUBRIQUE, "surfaces").isHidden()
    onglet.filtre.setText("")
    assert not _ligne(onglet, RUBRIQUE, "surfaces").isHidden()
    appels = []
    monkeypatch.setattr(onglet.edition, "gerer_contacts", lambda: appels.append("contacts"))
    onglet._double_clic(_ligne(onglet, BIBLIOTHEQUE, "contacts"), 0)
    assert appels == ["contacts"]


def test_inp_sans_rubriques_de_cartes(page, tmp_path):
    """Cas limite : un .inp n'a ni panneau d'édition ni rubriques de cartes."""
    inp = tmp_path / "m.inp"
    inp.write_text("*NODE\n1, 0, 0, 0\n2, 1, 0, 0\n3, 0, 1, 0\n4, 0, 0, 1\n"
                   "*ELEMENT, TYPE=C3D4, ELSET=P\n1, 1, 2, 3, 4\n", encoding="utf-8")
    onglet = page.ouvrir(inp)
    assert onglet.arbre.topLevelItemCount() == 2 and onglet.rubriques == {}
    libelles = [l for l, _ in onglet.actions_menu(None)]
    assert libelles == ["Montrer toutes les pièces", "Cacher tous les groupes"]


# =============================================================================
# 1.6 : lot 7, conditions (GM15, BD1–BD3)
# =============================================================================

def test_blocage_de_la_piece_designee_puis_enregistre(page, bille, monkeypatch):
    from bureau.hub_gui_modele import RUBRIQUE
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    _choisir_piece(onglet, 1)
    vus = {}

    def remplir(boite):
        vus["cochees"] = boite.pieces()                              # BD3
        boite.cases[5].setChecked(True)                              # Wz en plus
        boite.titre.setText("Mur")
        boite.accept()
        return boite.ajout is not None

    monkeypatch.setattr(panneau, "executer", remplir)
    assert panneau.ouvrir_condition("BCS")
    assert vus["cochees"] == [1]
    assert "Blocage « Mur » sur pièce 1 (/BCS 1002)" == panneau.liste_attente.item(0).text()
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    panneau.enregistrer()
    assert _ligne(onglet, RUBRIQUE, "conditions_limites").text(1) == "2"


def test_boite_vitesse_grisee_tant_que_rien_n_est_saisi(page, bille):
    """Cas limite (BD1) : vitesse vide = bouton grisé et motif ; un groupe choisi d'avance."""
    from PySide6.QtWidgets import QDialogButtonBox
    from bureau.hub_gui_condition import BoiteCondition
    onglet = page.ouvrir(bille)
    modele = onglet.edition.modele
    boite = BoiteCondition(modele, [], "INIVEL", None, groupe=2)
    assert boite.choix_groupe.isChecked()
    assert not boite.boutons.button(QDialogButtonBox.Ok).isEnabled()
    assert "non nulle" in boite.motif.text()
    boite.vitesses[0].setText("-30000")
    assert boite.boutons.button(QDialogButtonBox.Ok).isEnabled()
    assert "/INIVEL/TRA/3" in boite.apercu.toPlainText()
    assert "mm/s" in boite.etiquette_unites.text() or "Mg mm s" in boite.etiquette_unites.text()
    boite.reject()


def test_menu_d_un_groupe_propose_les_conditions(page, bille):
    from bureau.hub_gui_modele import GROUPE
    onglet = page.ouvrir(bille)
    libelles = [l for l, _ in onglet.actions_menu((GROUPE, 2))]
    assert "Bloquer ce groupe (/BCS)…" in libelles
    assert "Vitesse initiale de ce groupe (/INIVEL)…" in libelles


# =============================================================================
# 1.7 : lot 7, sélection à la souris (GM16, MO7–MO10, ED17–ED19, BD4)
# =============================================================================

def _une_face(onglet):
    """Une face extérieure d'un élément de la bille, sans clic (MO8)."""
    vue = onglet.vue
    bloc = next(b for b in vue.maillage.blocs if b.genre in ("hexa8", "tetra4", "penta6", "tetra10"))
    rangs = vue.maillage.rangs()
    position = vue.maillage.coordonnees[rangs[bloc.noeuds[0][0]]]
    return vue.face_d_element(bloc.piece, bloc.numeros[0], position)


def test_selection_souris_groupe_surface_et_blocage_puis_enregistre(page, bille, monkeypatch):
    from bureau.hub_gui_modele import NOEUDS, DESIGNER
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    assert onglet.section_choix.isHidden()                         # rien choisi, mode désigner
    onglet.regler_mode(NOEUDS)
    assert not onglet.section_choix.isHidden() and not onglet.case_sonde.isEnabled()
    assert not onglet.boutons_choix["grnod"].isEnabled()
    face = _une_face(onglet)
    assert len(face) in (3, 4)
    assert onglet.basculer_face(face) and not onglet.basculer_face(tuple(reversed(face)))  # retirée
    onglet.basculer_face(face)
    onglet.choix_noeuds |= {int(n) for n in onglet.vue.maillage.ids[:3]}
    onglet._maj_choix()
    assert onglet.boutons_choix["surf"].isEnabled() and len(onglet.vue._acteurs_choix) == 2
    monkeypatch.setattr(panneau, "saisir_titre", lambda quoi, defaut: "Appui")
    assert onglet.creer_groupe_choisi() and onglet.creer_surface_choisie()
    textes = [panneau.liste_attente.item(r).text() for r in range(panneau.liste_attente.count())]
    assert textes[0].startswith("Groupe de nœuds « Appui » (/GRNOD/NODE ")
    assert textes[1].startswith("Surface « Appui » (/SURF/SEG 103, 1 face(s))")
    vus = {}

    def remplir(boite):
        vus["noeuds"] = boite.choix_noeuds.isChecked()              # BD4
        boite.accept()
        return boite.ajout is not None

    monkeypatch.setattr(panneau, "executer", remplir)
    assert onglet.condition_sur_choix("BCS") and vus["noeuds"]
    assert "nœud(s) sélectionné(s)" in panneau.liste_attente.item(2).text()
    monkeypatch.setattr(panneau, "confirmer", lambda *a: True)
    panneau.enregistrer()
    texte = bille.read_text(encoding="latin-1")
    assert "/SURF/SEG/103" in texte and texte.count("/GRNOD/NODE/") >= 8
    assert onglet.noeuds_choisis()                                  # survit à l'enregistrement
    onglet.vider_choix()
    onglet.regler_mode(DESIGNER)
    assert onglet.section_choix.isHidden() and onglet.case_sonde.isEnabled()


def test_titre_annule_ou_selection_vide_rien_en_attente(page, bille, monkeypatch):
    """Cas limites : titre annulé = rien ; surface sans face = motif affiché."""
    onglet = page.ouvrir(bille)
    panneau = onglet.edition
    onglet.choix_noeuds = {int(onglet.vue.maillage.ids[0])}
    monkeypatch.setattr(panneau, "saisir_titre", lambda quoi, defaut: None)
    assert not onglet.creer_groupe_choisi()
    monkeypatch.setattr(panneau, "saisir_titre", lambda quoi, defaut: defaut)
    assert not onglet.creer_surface_choisie()
    assert "aucune face" in panneau.etiquette_etat.text()
    assert panneau.liste_attente.count() == 0


def test_inp_montre_la_selection_sans_boutons_d_edition(page, tmp_path):
    from bureau.hub_gui_modele import FACES
    inp = tmp_path / "m.inp"
    inp.write_text("*NODE\n1, 0, 0, 0\n2, 1, 0, 0\n3, 0, 1, 0\n4, 0, 0, 1\n"
                   "*ELEMENT, TYPE=C3D4, ELSET=P\n1, 1, 2, 3, 4\n", encoding="utf-8")
    onglet = page.ouvrir(inp)
    onglet.regler_mode(FACES)
    assert all(b.isHidden() for b in onglet.boutons_choix.values())
    assert not onglet.creer_groupe_choisi() and not onglet.condition_sur_choix("BCS")


# =============================================================================
# 1.8 : lot M0 du chantier mailleur, face entière par angle (MO11, GM17)
# =============================================================================

def test_face_entiere_d_un_cube_et_d_une_coque(vue):
    """MO11 : un cube seul : la face seule sous 90°, les 6 au-delà ; une coque
    donne elle-même ; une face hors de la peau ou une pièce inconnue : rien."""
    face = vue.face_d_element(1, 5, (0.5, 0.0, 0.5))
    assert [set(f) for f in vue.faces_par_angle(1, face, 30)] == [set(face)]
    toutes = vue.faces_par_angle(1, face, 91)
    assert len(toutes) == 6 and set(toutes[0]) == set(face)
    assert vue.faces_par_angle(2, (13, 11, 12)) == [(11, 12, 13)]
    assert vue.faces_par_angle(1, (11, 12, 17)) == []            # pas une face de la peau
    assert vue.faces_par_angle(9, face) == [] and vue.faces_par_angle(1, (11, 12, 999)) == []


def test_face_entiere_orientee_comme_face_sous(vue):
    """MO11 = MO9 : les faces rendues ont la normale sortante, comme face_d_element."""
    import numpy as np
    rangs = vue.maillage.rangs()
    centre = vue.maillage.coordonnees.mean(axis=0)
    for face in vue.faces_par_angle(1, vue.face_d_element(1, 5, (0.5, 0.5, 1.0)), 91):
        sommets = vue.maillage.coordonnees[[rangs[n] for n in face]]
        assert np.dot(hm._normale(sommets), sommets.mean(axis=0) - centre) > 0


def test_face_entiere_de_la_bille_toute_face_cliquable_est_sur_la_peau(page, bille):
    """MO8 et MO11 d'accord sur un vrai modèle : chaque face donnée par
    face_d_element est retrouvée sur la peau ; une face du mur s'arrête à
    ses arêtes."""
    onglet = page.ouvrir(bille)
    vue = onglet.vue
    rangs = vue.maillage.rangs()
    trouvees = 0
    for bloc in vue.maillage.blocs[:4]:
        for numero, noeuds in list(zip(bloc.numeros, bloc.noeuds))[:20]:
            face = vue.face_d_element(bloc.piece, numero, vue.maillage.coordonnees[rangs[noeuds[0]]])
            if face is not None and vue.peau(bloc.piece).trouver(rangs[n] for n in face) is not None:
                assert set(vue.faces_par_angle(bloc.piece, face, 30)[0]) == set(face)
                trouvees += 1
    assert trouvees > 0
    mur = vue.peau(1)
    entiere = vue.faces_par_angle(1, vue._numeros(list(mur.coins(0))), 30)
    assert 1 < len(entiere) < len(mur)


def test_mode_face_entiere_ajoute_puis_retire_tout(page, bille):
    """GM17 : angle visible dans ce mode seulement ; l'ensemble trouvé est
    ajouté, puis retiré en entier en recliquant sa face de départ ; les
    boutons /SURF suivent."""
    from bureau.hub_gui_modele import DESIGNER, ENTIERES
    onglet = page.ouvrir(bille)
    assert onglet.champ_angle.isHidden()
    onglet.regler_mode(ENTIERES)
    assert not onglet.champ_angle.isHidden() and onglet.champ_angle.value() == 30
    assert "en entier" in onglet.etiquette_choix.text()
    vue = onglet.vue
    depart = tuple(vue._numeros(list(vue.peau(1).coins(0))))
    faces = vue.faces_par_angle(1, depart, onglet.champ_angle.value())
    assert onglet.basculer_faces(depart, faces)
    assert len(onglet.choix_faces) == len(faces) and onglet.boutons_choix["surf"].isEnabled()
    assert not onglet.basculer_faces(tuple(reversed(depart)), faces)      # retirée en entier
    assert onglet.choix_faces == {}
    onglet.regler_mode(DESIGNER)
    assert onglet.champ_angle.isHidden()


def test_face_entiere_sous_un_clic_reel(vue):
    vue.fenetre.SetSize(300, 300)
    vue.montrer_piece(2, False)
    vue.mettre_a_jour()
    vue.orienter("+y")
    try:
        vue.fenetre.Render()
    except Exception:  # noqa: BLE001
        pytest.skip("rendu hors écran indisponible")
    trouve = vue.face_entiere_sous(150, 150, 30)
    if trouve is None:
        pytest.skip("rendu hors écran sans profondeur sur ce poste")
    assert trouve["piece"] == 1 and len(trouve["faces"]) == 1
    assert vue.face_entiere_sous(1, 1) is None                       # rien dans le coin


def test_page_modele_sans_titre_boutons_au_bout_des_onglets(page, bille):
    """U26 : pas de ligne de titre ; les boutons suivent l'ouverture et la fermeture."""
    assert page.onglets.cornerWidget() is None and not page.commandes.isHidden()
    for _ in range(2):                                              # aller-retour, deux fois
        page.ouvrir(bille)
        assert page.onglets.cornerWidget() is page.commandes and not page.commandes.isHidden()
        page.fermer_onglet(0)
        assert page.onglets.cornerWidget() is None and page.layout().itemAt(0).widget() is page.commandes
        assert not page.commandes.isHidden()


# =============================================================================
# Lot 1b : boîte de détonation /DFS (ED24)
# =============================================================================

def test_boite_detonation_point_compose(page, bille):
    from PySide6.QtWidgets import QDialogButtonBox
    from bureau.hub_gui_detonation import BoiteDetonation
    onglet = page.ouvrir(bille)
    boite = BoiteDetonation(onglet.edition.modele, [], "DETPOINT")
    try:
        assert not boite.boutons.button(QDialogButtonBox.Ok).isEnabled()   # matériau absent
        assert "atériau" in boite.motif.text()
        boite.materiau.setText("11")
        assert boite.boutons.button(QDialogButtonBox.Ok).isEnabled()
        texte = boite.apercu.toPlainText()
        assert texte.splitlines()[0] == "/DFS/DETPOINT/1"
        boite.accept()
        assert boite.ajout is not None and boite.ajout.ids == (("DFS", (1,)),)
    finally:
        boite.deleteLater()


def test_boite_detonation_plan_compose(page, bille):
    from bureau.hub_gui_detonation import BoiteDetonation
    onglet = page.ouvrir(bille)
    boite = BoiteDetonation(onglet.edition.modele, [], "DETPLAN")
    try:
        boite.materiau.setText("11")
        texte = boite.apercu.toPlainText()
        assert "/DFS/DETPLAN/1" in texte
        assert f"{0:>20}{0:>20}{1:>20}" in texte                    # normale par défaut 0 0 1
        boite.accept()
        assert boite.ajout is not None and boite.ajout.genre == "DETPLAN"
    finally:
        boite.deleteLater()


def test_boite_detonation_noeuds_selection_et_groupe(page, bille):
    from bureau.hub_gui_detonation import BoiteDetonation
    onglet = page.ouvrir(bille)
    modele = onglet.edition.modele
    # Sélection de plusieurs nœuds -> /GRNOD/NODE + /DFS/DETPOINT/SET
    boite = BoiteDetonation(modele, [], "DETPOINT", noeuds=[12, 3, 12, 8])
    try:
        assert boite.choix_noeuds.isChecked()
        boite.materiau.setText("1")
        texte = boite.apercu.toPlainText()
        assert "/GRNOD/NODE/" in texte and "/DFS/DETPOINT/SET/1" in texte
    finally:
        boite.deleteLater()
    # Groupe existant pré-sélectionné (bille contient le GRNOD 1001)
    boite = BoiteDetonation(modele, [], "DETPOINT", groupe=1001)
    try:
        assert boite.choix_groupe.isChecked()
        assert boite.liste_groupes.currentData() == 1001
    finally:
        boite.deleteLater()


def test_panneau_detonation_puis_liste_attente(page, bille, monkeypatch):
    onglet = page.ouvrir(bille)
    panneau = onglet.edition

    def remplir(boite):
        boite.materiau.setText("11")
        boite.accept()
        return boite.ajout is not None

    monkeypatch.setattr(panneau, "executer", remplir)
    assert panneau.ouvrir_detonation("DETPOINT")
    textes = [panneau.liste_attente.item(r).text()
              for r in range(panneau.liste_attente.count())]
    assert any("Détonation ponctuelle" in t and "/DFS 1" in t for t in textes)


def test_menu_detonation_groupe_rubrique_et_bouton_selection(page, bille):
    from bureau.hub_gui_modele import GROUPE, RUBRIQUE
    onglet = page.ouvrir(bille)
    assert "dfs" in onglet.boutons_choix
    groupes = [l for l, _ in onglet.actions_menu((GROUPE, 2))]
    assert any("Détoner ce groupe" in l for l in groupes)
    rubrique = [l for l, _ in onglet.actions_menu((RUBRIQUE, "conditions_limites"))]
    assert any("détonation ponctuelle" in l.lower() for l in rubrique)
    assert any("détonation plane" in l.lower() for l in rubrique)
