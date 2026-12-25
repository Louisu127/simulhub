# -*- coding: utf-8 -*-
"""
VERSION : 1.2 (2026-12-25 : éléments à un point signalés au bilan) ; 1.1 (2026-12-22)
M9, ergonomie du pré-processeur : un test par invariant (GG23–GG28, GD15–GD18, EC3–EC4, BL1–BL3, RG1–RG3).

Tout se fait hors écran, sur deux cubes et un petit maillage mixte (C3D8, C3D6,
C3D5 et C3D4). Aucun lancement de Gmsh, du Starter ou de l'Engine."""
from __future__ import annotations

__version__ = "1.1"

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("vtkmodules.vtkRenderingCore")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QMenu, QMessageBox  # noqa: E402

from bureau.hub_gui_bilan import ListeBilan, Motif, rattacher  # noqa: E402
from bureau.hub_gui_regroupement import BILAN, RENDU, Regroupement  # noqa: E402
from mailleur import hub_definitions_cao as dc, hub_fichier_modele as fm, hub_maillage_cao as mc  # noqa: E402
from test_hub_geometrie import etude_cao, fabrique, geometrie_deux_cubes  # noqa: E402,F401
from test_hub_maillage_cao import maillage_mixte, quatre  # noqa: E402


def maillage_c3d5() -> mc.MaillageCAO:
    """Le maillage mixte, plus une pyramide sous l'hexaèdre. La peau est sur les faces 1 et 7 des cubes."""
    m = maillage_mixte()
    m.noeuds = np.vstack([m.noeuds, [.5, .5, -1]])
    m.noeuds_ids = np.arange(1, 16)
    m.elements = np.vstack([m.elements, [0, 3, 2, 1, 14, -1, -1, -1]])
    m.elements_ids = np.arange(1, 5)
    m.elements_pieces = np.array([1, 1, 2, 1])
    m.elements_types = np.array([8, 6, 4, 5])
    m.qualites = np.full(4, .8)
    m.faces_tags, m.faces_debuts = np.array([1, 7]), np.array([0, 3, 6])
    m.faces_noeuds = np.array([0, 1, 14, 10, 11, 12])
    m.peau, m.peau_faces = quatre([[0, 1, 14], [10, 12, 11]]), np.array([1, 7])
    return m


def ouvrir(fabrique, etude):  # noqa: F811
    from bureau.hub_gui_geometrie import OngletGeometrie
    from test_hub_definitions_cao import ressources_d_essai
    cao, chemin = etude
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_d_essai())
    o.afficher(geometrie_deux_cubes())
    return o


@pytest.fixture
def onglet(fabrique, etude_cao):  # noqa: F811
    o = ouvrir(fabrique, etude_cao)
    yield o
    o.modifie = False
    o.fermer()


def etude_complete(o) -> None:
    """Matériau partout, un blocage sur une sélection, une vitesse sur une pièce : prêt à générer."""
    b = o.branche_modele
    o.choisir_pieces([1, 2])
    b.ajouter_materiau("S355 essai")
    o.choisir_faces([1])
    o.nommer_choix("Appui")
    b.ajouter_condition(dc.BCS)
    o.choisir_pieces([2])
    b.ajouter_condition(dc.INIVEL)
    b.champs_vitesse[2].setText("-1000")
    b.champs_vitesse[2].editingFinished.emit()
    o.recevoir_maillage(maillage_c3d5())


def camera(o):
    c = o.vue.renderer.GetActiveCamera()
    return c.GetPosition(), c.GetFocalPoint(), c.GetViewUp()


# --- regroupement (RG1–RG3) et bilan (BL1–BL3), sans onglet -----------------------------------

def test_un_groupe_execute_chaque_demande_une_fois():
    faits, r = [], Regroupement()
    r.demander(RENDU, lambda: faits.append("rendu"))                     # hors groupe : tout de suite
    assert faits == ["rendu"]
    with r:
        r.demander(RENDU, lambda: faits.append("r"))
        with r:
            r.demander(BILAN, lambda: (faits.append("b"), r.demander(RENDU, lambda: faits.append("r"))))
        assert faits == ["rendu"]
    assert faits == ["rendu", "b", "r"]                                  # bilan d'abord, un seul rendu
    with pytest.raises(ValueError), r:
        r.demander(RENDU, lambda: faits.append("malgré"))
        raise ValueError
    assert faits[-1] == "malgré" and r.niveau == 0                      # RG3


def test_rattacher_un_motif_a_son_objet():
    objets = [("a", "Appui 1"), ("b", "Appui 1 : bis"), ("c", "Choc"), ("p", "Pièce 3")]
    assert rattacher("Appui 1 : cochez un degré", objets) == ("a",)
    assert rattacher("Appui 1 : bis : cochez un degré", objets) == ("b",)
    assert rattacher("Choc: no speed", objets) == ("c",)                 # l'anglais n'a pas d'espace
    assert rattacher("Pièce 3 : absente", objets) == ("p",)
    assert rattacher("Sélection « choc » à refaire", objets) == ("c",)
    assert rattacher("Catalogue indisponible.", objets) == ()


def test_liste_du_bilan_separe_refus_et_remarques(onglet):
    liste, demandes = ListeBilan(), []
    liste.demande.connect(demandes.append)
    liste.poser([Motif("à voir", False, ("x",)), Motif("bloquant", True, ("y",)), Motif("sans lien", True)])
    textes = [liste.item(i).text() for i in range(liste.count())]
    assert textes[0].startswith("À corriger") and textes[1:3] == ["bloquant", "sans lien"]
    assert textes[3].startswith("À vérifier") and textes[4] == "à voir"
    for i in range(liste.count()):
        liste.itemClicked.emit(liste.item(i))
    assert demandes == ["y", "x"]                                        # ni les titres, ni la phrase sans objet


# --- vue 3D : modes, visibilité, caméra (GG22, GG25, EC4) ---------------------------------------

def test_modes_grises_sans_maillage_a_jour(onglet):
    noeuds = onglet.choix_mode.findData("noeuds")
    bouton = onglet.choix_mode._groupe.button(noeuds)
    assert not bouton.isEnabled() and bouton.toolTip()
    onglet.recevoir_maillage(maillage_c3d5())
    assert bouton.isEnabled()
    onglet.choix_mode.setCurrentIndex(noeuds)
    assert onglet.mode_choix == "noeuds" and bouton.isChecked()
    onglet._parametres_pieces[1]["taille"] = 77.0                        # maillage périmé
    onglet._reglage_change()
    assert onglet.maillage_perime() and onglet.mode_choix == "faces" and not bouton.isEnabled()


def test_masquer_garde_le_reste_du_choix_et_la_camera(onglet):
    onglet.choisir_faces([1, 7])
    avant = camera(onglet)
    onglet.edition.visibilite("masquer", [2])
    assert onglet.faces_choisies == [1] and camera(onglet) == avant
    assert not onglet.vue.face_visible(7) and onglet.edition.boutons["tout"].isEnabled()
    onglet.edition.visibilite("tout")
    assert onglet.vue.tout_visible() and onglet.faces_choisies == [1] and camera(onglet) == avant
    assert not onglet.edition.boutons["tout"].isEnabled()
    onglet.edition.visibilite("isoler")                                  # la pièce de la face choisie
    assert onglet.edition.pieces_montrees() == [1] and onglet.faces_choisies == [1]
    # Par la case de l'arbre : même effet.
    onglet._lignes_pieces[1].setCheckState(0, Qt.Unchecked)
    assert onglet.choix_vide() and onglet.edition.pieces_montrees() == []


def test_masquer_retire_noeuds_elements_et_symboles_caches(onglet):
    etude_complete(onglet)
    b = onglet.branche_modele
    onglet.choix_mode.setCurrentIndex(onglet.choix_mode.findData("elements"))
    onglet.elements_choisis = [1, 3, 4]
    onglet._appliquer_choix([])
    onglet.edition.visibilite("masquer", [2])
    assert onglet.elements_choisis == [1, 4]
    onglet.noeuds_choisis, onglet.elements_choisis = [1, 11, 15], []     # 11 : tétraèdre de la pièce 2
    onglet.edition.apres_visibilite()
    assert onglet.noeuds_choisis == [1, 15]
    onglet.edition.visibilite("tout")
    onglet.choix_mode.setCurrentIndex(0)
    b.choisir(("m_condition", 0))                                        # blocage sur la face 1, pièce 1
    def symboles():
        return [c for c in onglet.vue._acteurs_choix if c.startswith("symbole_")]
    c = dict(b.definitions.conditions[0])
    s = onglet.modele.selection("Appui")
    assert len(onglet.edition.positions(c, s)) and symboles()
    onglet.edition.visibilite("masquer", [1])
    assert not len(onglet.edition.positions(c, s)) and not symboles()
    assert b.definitions.conditions[0] == c and s.numeros() == [1]       # la cible enregistrée ne change pas


@pytest.mark.parametrize("mode", ["faces", "points", "pieces", "noeuds", "elements"])
def test_clic_dans_le_vide_vide_la_selection(onglet, monkeypatch, mode):
    etude_complete(onglet)
    onglet.choix_mode.setCurrentIndex(onglet.choix_mode.findData(mode))
    onglet.selection_courante = onglet.modele.selection("Appui")
    onglet.choisir_faces([1])
    for nom in ("face_sous", "sommet_sous"):
        monkeypatch.setattr(onglet.vue, nom, lambda *a: None)
    monkeypatch.setattr(onglet.vue, "entite_sous", lambda *a: None)
    onglet.cliquer(0, 0, ajouter=True)
    assert onglet.faces_choisies == [1]                                  # Ctrl : on garde
    onglet.cliquer(0, 0)
    assert onglet.choix_vide() and onglet.edition.cible() is None        # aucune cible oubliée
    assert onglet.modele.selection("Appui") is not None                  # la sélection nommée existe toujours


def test_noeud_trop_loin_sur_un_element_n_est_pas_du_vide(onglet, monkeypatch):
    etude_complete(onglet)
    onglet.choix_mode.setCurrentIndex(onglet.choix_mode.findData("noeuds"))
    onglet.choisir_entites("noeuds", [1])
    monkeypatch.setattr(onglet.vue, "entite_sous", lambda x, y, noeud: None if noeud else (1, 1))
    onglet.cliquer(0, 0)
    assert onglet.noeuds_choisis == [1]


def test_cadrer_le_choix_ne_tourne_pas_la_vue(onglet):
    def direction():
        p, f, _ = camera(onglet)
        v = np.subtract(f, p)
        return v / np.linalg.norm(v), np.linalg.norm(v)
    d0, r0 = direction()
    onglet.choisir_faces([7])
    assert onglet.cadrer_choix()
    d1, r1 = direction()
    assert np.allclose(d0, d1) and r1 < r0
    centre = geometrie_deux_cubes().point_de_face(7)
    assert np.linalg.norm(np.subtract(camera(onglet)[1], centre)) < 1
    onglet.vider_choix()
    assert not onglet.cadrer_choix() and np.isclose(direction()[1], r0, rtol=.05)      # vide : tout le modèle


def test_piquage_exact_sur_une_pyramide():
    """Le rayon passe au-dessus de l'arête latérale : la boîte est touchée, la pyramide non."""
    from vue3d.hub_edition_cao import CapteurIndexe, points_vtk, volume
    from test_hub_m8_pyramides import pyramide
    m = pyramide()                                                       # base 2 x 2, sommet à z = 2
    acteur = volume(points_vtk(m.noeuds), m.elements, 5)
    from vtkmodules.vtkRenderingCore import vtkRenderer, vtkRenderWindow
    fenetre, rendu = vtkRenderWindow(), vtkRenderer()
    fenetre.SetOffScreenRendering(1)
    fenetre.SetSize(200, 200)
    fenetre.AddRenderer(rendu)
    rendu.AddActor(acteur)
    c = rendu.GetActiveCamera()
    c.ParallelProjectionOn()
    c.SetPosition(1, -10, 1)
    c.SetFocalPoint(1, 0, 1)
    c.SetViewUp(0, 0, 1)
    c.SetParallelScale(1.2)
    c.SetClippingRange(1, 30)
    def ecran(x, z):
        return 100 + (x - 1) / 1.2 * 100, 100 + (z - 1) / 1.2 * 100
    capteur = CapteurIndexe()
    assert capteur.viser(*ecran(1, 1), rendu, [acteur]) is not None
    assert capteur.viser(*ecran(.1, 1.8), rendu, [acteur]) is None


# --- cible, noms, suppression (GG24, GG26, GD16–GD18) ----------------------------------------------

def test_cible_jamais_prise_sur_une_ancienne_selection(onglet, monkeypatch):
    b = onglet.branche_modele
    onglet.choisir_faces([1])
    onglet.nommer_choix("Appui")
    onglet.choisir_faces([7])                                            # autre choix, « Appui » reste courante
    onglet.selection_courante = onglet.modele.selection("Appui")
    assert onglet.edition.cible() is None
    monkeypatch.setattr(onglet, "_demander_nom", lambda titre, propose: "Choc")
    b.nouvelle_condition(dc.BCS)
    assert b.definitions.conditions[-1]["selection"] == "Choc"
    assert onglet.modele.selection("Choc").numeros() == [7]
    monkeypatch.setattr(onglet, "_demander_nom", lambda titre, propose: None)       # annuler
    onglet.choisir_faces([2])
    b.nouvelle_condition(dc.BCS)
    assert len(b.definitions.conditions) == 1
    onglet.choisir_pieces([2])                                           # pièces entières : pas de question
    b.nouvelle_condition(dc.INIVEL)
    assert b.definitions.conditions[-1]["pieces"] == [2] and not b.definitions.conditions[-1]["selection"]


def test_nom_deja_pris_refuse_et_dit(onglet):
    b = onglet.branche_modele
    onglet.choisir_pieces([1])
    b.ajouter_condition(dc.BCS)
    b.ajouter_condition(dc.BCS)
    b.champ_nom_condition.setText("blocage 1")
    b.champ_nom_condition.editingFinished.emit()
    assert [c["nom"] for c in b.definitions.conditions] == ["Blocage 1", "Blocage 2"]
    assert b.champ_nom_condition.text() == "Blocage 2" and "déjà pris" in onglet.bandeau.text()
    b.champ_nom_condition.setText("Bride")
    b.champ_nom_condition.editingFinished.emit()
    assert b.definitions.conditions[1]["nom"] == "Bride" and "déjà pris" not in onglet.bandeau.text()


def test_supprimer_demande_et_dit_les_usages(onglet, monkeypatch):
    b, questions = onglet.branche_modele, []
    onglet.choisir_faces([1])
    onglet.nommer_choix("Appui")
    b.ajouter_condition(dc.BCS)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: questions.append(a[2]) or QMessageBox.No)
    onglet.selection_courante = onglet.modele.selection("Appui")
    assert not onglet._demander_suppression_selection()
    assert "Blocage 1" in questions[-1] and onglet.modele.selection("Appui") is not None
    assert not b.demander_suppression(("m_condition", 0)) and len(b.definitions.conditions) == 1
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Yes)
    assert b.demander_suppression(("m_condition", 0)) and not b.definitions.conditions
    assert b.courante == ("m_branche", dc.BCS)                           # la famille reste choisie
    assert onglet.fiches.currentWidget() is b.fiche_apercu


def test_menus_de_l_arbre(onglet):
    b = onglet.branche_modele
    onglet.choisir_pieces([1])
    b.ajouter_condition(dc.BCS)
    menu = QMenu()
    b._actions_ligne(menu, ("m_condition", 0))
    textes = [a.text() for a in menu.actions()]
    assert textes[:4] == ["Renommer", "Désactiver", "Dupliquer", "Supprimer…"] and "Isoler" in textes
    menu = QMenu()
    b._actions_ligne(menu, ("m_branche", "contacts"))
    assert [a.text() for a in menu.actions()][0] == "Contact…"
    assert "Blocage (condition aux limites)" not in [a.text() for a in menu.actions()]


# --- bilan et navigation (GG28, GD15) ---------------------------------------------------------------

def test_bilan_mene_a_la_fiche_et_marque_les_lignes(onglet):
    etude_complete(onglet)
    b, a = onglet.branche_modele, onglet.atelier_calcul
    assert b.problemes_export() == [] and b.motifs == [] and a.generer.isEnabled()
    b.definitions.materiaux[0]["pieces"] = [1]
    b.definitions.conditions[1]["vitesse"] = ["0", "", ""]
    b._ranger()
    assert not a.generer.isEnabled()
    par_cle = {m.cles[0]: m.texte for m in b.motifs}
    assert "Cube B" in par_cle[("m_piece", 2)] and ("m_condition", 1) in par_cle
    assert b._lignes[("m_condition", 1)].text(1) == "⚠"
    assert b._lignes[("m_piece", 2)].text(1) == "—" and b._lignes[("m_piece", 2)].toolTip(1)
    assert b._lignes[("m_branche", "pieces")].text(1) == "⚠ 1 / 2"
    onglets = onglet.onglets_arbres
    assert not onglets.tabIcon(2).isNull() and onglets.tabIcon(3).isNull()
    b.bilan_calcul()
    assert onglet.fiches.currentWidget() is a.bilan
    a.liste.demande.emit(("m_condition", 1))
    assert onglet.fiches.currentWidget() is b.fiche_condition and b.courante == ("m_condition", 1)
    assert "vitesse" in onglet.bandeau.text() and not onglet.bandeau.isHidden()
    b.champs_vitesse[0].setText("5")
    b.champs_vitesse[0].editingFinished.emit()
    assert onglet.bandeau.isHidden() and b._lignes[("m_condition", 1)].text(1) != "⚠"


def test_bilan_ouvre_calcul_et_selections(onglet):
    etude_complete(onglet)
    c, b, a = onglet.modele.calcul, onglet.branche_modele, onglet.atelier_calcul
    c.fin = "zéro"
    c.charges.append(dict(nom="Appui forcé", genre="CLOAD", selection="", axe="Z", courbe="0 0\n1 1", actif=True))
    a.remplir()
    cles = {cle for m in b.motifs for cle in m.cles}
    assert {("engine", -1), ("charges", 0)} <= cles
    assert not onglet.onglets_arbres.tabIcon(3).isNull()
    assert onglet.aller(("charges", 0)) and onglet.fiches.currentWidget() is a.detail and a.cle == ("charges", 0)
    assert a._lignes[("charges", 0)].text(1).startswith("⚠")
    assert onglet.aller(("engine", -1)) and onglet.fiches.currentWidget() is a.fiche
    assert onglet.aller(("selection", "Appui")) and onglet.onglets_arbres.currentIndex() == 0
    assert onglet.selection_courante.nom == "Appui"
    assert not onglet.aller(("charges", 9)) and not onglet.aller(("selection", "absente"))


def test_avertissement_ne_bloque_pas(onglet):
    etude_complete(onglet)
    a = onglet.atelier_calcul
    onglet.modele.calcul.provisoire = True
    a.actualiser()
    assert a.generer.isEnabled() and [m.refus for m in a.liste.motifs] == [False]


def test_plasticite_a_un_point_au_bilan(onglet, monkeypatch):
    """ER6 : la remarque de l'export est montrée avant la génération, rattachée à sa ligne, sans bloquer."""
    from mailleur import hub_export_rad
    etude_complete(onglet)
    b, a = onglet.branche_modele, onglet.atelier_calcul
    nom = b.definitions.materiaux[0]["nom"]
    monkeypatch.setattr(hub_export_rad, "remarques_formulation", lambda *_: [f"{nom} : un point"])
    for _ in range(2):                                   # le cache des interactions ne doit pas l'accumuler
        b._bilan()
        assert [m.texte for m in b.remarques] == [f"{nom} : un point"] and not b.motifs
    assert ("m_materiau", 0) in b.remarques[0].cles and a.generer.isEnabled()


def test_un_geste_un_bilan_un_rendu(onglet, monkeypatch):
    etude_complete(onglet)
    b, n = onglet.branche_modele, {"bilan": 0, "rendu": 0}
    b.choisir(("m_condition", 0))
    export, demander = b.problemes_export, onglet.regroupement.demander
    monkeypatch.setattr(b, "problemes_export", lambda: (n.__setitem__("bilan", n["bilan"] + 1), export())[1])

    def compter(nom, action):
        demander(nom, (lambda: (n.__setitem__("rendu", n["rendu"] + 1), action())) if nom == RENDU else action)
    monkeypatch.setattr(onglet.regroupement, "demander", compter)
    for geste in (lambda: b.cases_ddl[0].toggle(), lambda: b.choisir(("m_condition", 1)),
                  lambda: onglet.choisir_faces([3]), lambda: b.ajouter_condition(dc.BCS),
                  lambda: b.basculer_actif(("m_condition", 0)), lambda: b.supprimer(("m_condition", 2))):
        n.update(bilan=0, rendu=0)
        geste()
        assert n["bilan"] <= 1 and n["rendu"] == 1, n


def test_arbre_garde_le_repli(onglet):
    etude_complete(onglet)
    b = onglet.branche_modele
    onglet.onglets_arbres.setCurrentWidget(b.arbre)
    b._lignes[("m_branche", "pieces")].setExpanded(False)
    b.basculer_actif(("m_condition", 0))
    assert not b._lignes[("m_branche", "pieces")].isExpanded()
    assert b._lignes[("m_branche", dc.BCS)].isExpanded()


# --- enregistrement et .rad ------------------------------------------------------------------------

def _paire(o) -> list[bytes]:
    from mailleur import hub_export_rad as export
    b = o.branche_modele
    assert b.ecrire_starter(attendre=True), b.motifs
    assert "Starter écrit" in b.dernier_rapport, b.dernier_rapport
    return [f.read_bytes() for f in export.sorties(o.modele.calcul.projet(o.chemin_maillage.resolve()))]


def test_naviguer_ne_change_ni_l_etude_ni_les_deux_rad(fabrique, etude_cao):  # noqa: F811
    o = ouvrir(fabrique, etude_cao)
    etude_complete(o)
    assert set(o.maillage.elements_types) == {4, 5, 6, 8}                # dont C3D5
    assert o.enregistrer() is not None
    shm, rad = etude_cao[1].read_bytes(), _paire(o)
    b = o.branche_modele
    for cle in list(b._lignes):
        b.choisir(cle)
    for i in range(4):
        o.onglets_arbres.setCurrentIndex(i)
    for i in range(5):
        o.choix_mode.setCurrentIndex(i)
    o.choix_mode.setCurrentIndex(0)
    o.choisir_faces([1])
    for action in ("isoler", "tout", "masquer"):
        o.edition.visibilite(action)
    o.cadrer_choix()
    o.recadrer()
    assert not o.modifie, "regarder ne modifie pas l'étude"
    assert _paire(o) == rad                                              # pièce encore masquée : export complet
    assert etude_cao[1].read_bytes() == shm
    o.fermer()
    # Réouverture : même étude, mêmes fichiers, tout est montré.
    o2 = ouvrir(fabrique, etude_cao)
    assert o2.vue.tout_visible() and o2.branche_modele.definitions.en_dict() == b.definitions.en_dict()
    o2.recevoir_maillage(maillage_c3d5())
    assert _paire(o2) == rad
    assert fm.lire(etude_cao[1]).selection("Appui").numeros() == [1]
    o2.modifie = False
    o2.fermer()
