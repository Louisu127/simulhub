# -*- coding: utf-8 -*-
"""SimulHub — RL1 à RL5, repères fixes, édition, génération native et affichage (VG15, GG29).
VERSION : 1.2 (2026-12-24, RL6) ; 1.1 (2026-12-24, RL4, RL5) ; 1.0 (2026-12-21)
"""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from mailleur import hub_calcul as ca, hub_fichier_modele as fm, hub_reperes as rp
from mailleur import hub_export_rad as ex, hub_definitions_cao as dc
from mailleur.hub_force_distribuee import DISTRIBUEE
from test_hub_export_rad import charge, solide
from test_hub_geometrie import etude_cao, fabrique, geometrie_deux_cubes  # noqa: F401

__version__ = "1.2"

# Ancienne forme O, Y, Z (liste) : X local = Y global, Y local = -X global. Y saisi est volontairement oblique.
LOCAL = [[1, 2, 3], [-1, 2, 4], [1, 2, 5]]


def test_axes():
    np.testing.assert_allclose(rp.base(LOCAL), [[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
    np.testing.assert_allclose(rp.base(None), np.eye(3))


def test_oxy():
    """RL6 : X′ suit OX, Z′ normal au plan, Y′ corrigé s'il est oblique. Une liste reste O, Y, Z."""
    points = [[1, 2, 3], [1, 5, 3], [-1, 9, 3]]
    np.testing.assert_allclose(rp.base(rp.depuis_points(points)), [[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
    np.testing.assert_allclose(rp.points_oxy(rp.depuis_points(points)), points)
    np.testing.assert_allclose(rp.base(rp.depuis_points(rp.points_oxy(LOCAL))), rp.base(LOCAL))
    assert rp.cle(rp.depuis_points(points)) == rp.cle(LOCAL)          # même carte /SKEW/FIX
    for faux in ({}, {"O": [0, 0, 0], "X": [1, 0, 0]}, rp.depuis_points([[0, 0, 0], [1, 0, 0], [2, 0, 0]])):
        with pytest.raises(ValueError):
            rp.base(faux)


@pytest.mark.parametrize("famille", ["conditions", "articulations", "charges"])
def test_sauvegarde_oxy(tmp_path, famille):
    """MF17 : format 9, relu à l'identique."""
    from mailleur import hub_articulations as ha
    cao = tmp_path / "bloc.step"
    cao.write_text("bloc")
    m, oxy = fm.nouveau(tmp_path / "essai.shm", cao), rp.depuis_points([[0, 0, 0], [0, 1, 0], [0, 0, 1]])
    if famille == "charges":
        m.calcul.charges = [dict(charge(), repere=oxy)]
    else:
        ligne = (dc.condition(dc.INIVEL, "V", pieces=[2], repere=oxy) if famille == "conditions"
                 else ha.articulation("J", repere=oxy))
        m.definitions = dc.Definitions(**{famille: [ligne]}).en_dict()
    fm.ecrire(m)
    assert json.loads(m.chemin.read_text(encoding="utf-8"))["version_format"] == 9
    relu = fm.lire(m.chemin)
    lignes = relu.calcul.charges if famille == "charges" else getattr(dc.Definitions.de_dict(relu.definitions), famille)
    assert lignes[0]["repere"] == oxy


@pytest.mark.parametrize("valeur", [[], [[0, 0, 0]]*3, [[0, 0, 0], [0, 0, 1], [0, 0, 2]],
                                    [[0, 0, 0], [0, 1, 0], [0, 0, "nan"]]])
def test_invalide(valeur):
    assert ca.Calcul(charges=[dict(charge(), repere=valeur)]).problemes("cas", ["Appui"])


def test_pression():
    assert ca.Calcul(charges=[dict(charge("PLOAD"), repere=LOCAL)]).problemes("cas", ["Appui"])


def test_sauvegarde(tmp_path):
    cao = tmp_path / "bloc.step"
    cao.write_text("bloc")
    m = fm.nouveau(tmp_path / "essai.shm", cao)
    m.calcul.charges = [dict(charge(), repere=LOCAL)]
    m.definitions = dc.Definitions(conditions=[dc.condition(dc.INIVEL, "V", pieces=[2],
                                                           vitesse=("1", "", ""), repere=LOCAL)]).en_dict()
    fm.ecrire(m)
    assert json.loads(m.chemin.read_text(encoding="utf-8"))["version_format"] == 4
    relu = fm.lire(m.chemin)
    assert relu.calcul.charges[0]["repere"] == LOCAL
    assert dc.Definitions.de_dict(relu.definitions).conditions[0]["repere"] == LOCAL


def generer(tmp_path, conditions, charges):
    projet = tmp_path / "cas.shm"
    return ex.generer(projet, solide(), {2: "Bloc"}, [fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])],
                      dc.Definitions(conditions=conditions), None, ca.Calcul(provisoire=True, charges=charges),
                      ex.empreintes(projet))


@pytest.mark.parametrize("genre", ["CLOAD", DISTRIBUEE, "GRAV", "IMPDISP", "IMPVEL"])
def test_champs_starter(tmp_path, genre):
    bloc = dc.condition(dc.BCS, "Base", selection="Appui", ddl=[True]+[False]*5, repere=LOCAL)
    vitesse = dc.condition(dc.INIVEL, "Vitesse", selection="Appui", vitesse=("0", "0", "1"), repere=LOCAL)
    r = generer(tmp_path, [bloc, vitesse], [dict(charge(genre), repere=LOCAL)])
    texte = r.copie.read_text(encoding="latin-1")
    assert texte.count("/SKEW/FIX/") == 1
    lignes = texte.split("/SKEW/FIX/1\n")[1].splitlines()[1:4]
    assert all(len(l) == 60 for l in lignes)
    assert [list(map(float, l.split())) for l in lignes] == [LOCAL[0], [-1, 0, 0], [0, 0, 1]]
    assert int(texte.split("/BCS/1\n")[1].splitlines()[2][10:20]) == 1
    assert int(texte.split("/INIVEL/TRA/1\n")[1].splitlines()[2][70:80]) == 1
    carte = "CLOAD" if genre == DISTRIBUEE else genre
    assert int(texte.split(f"/{carte}/1\n")[1].splitlines()[1][20:30]) == 1
    assert "/SKEW" not in r.moteur.read_text()


def test_conflit_axes_physiques(tmp_path):
    bloc = dc.condition(dc.BCS, "Appui Y", selection="Appui", ddl=[False, True]+[False]*4)
    with pytest.raises(ValueError, match="incompatible"):
        generer(tmp_path, [bloc], [dict(charge("IMPVEL", "X"), repere=LOCAL)])
    assert not list(tmp_path.glob("*.rad"))
    generer(tmp_path, [bloc], [dict(charge("IMPVEL", "Y"), repere=LOCAL)])


def test_identifiants():
    r = rp.Reperes(texte="/FRAME/FIX/1\n/SKEW/MOV/2")
    assert r.identifiant(dict(charge(), repere=LOCAL)) == 3
    assert r.identifiant(charge()) == 0


def test_dialogue_et_vecteur_3d():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLabel
    from bureau.hub_gui_reperes import DialogueRepere
    from bureau.hub_gui_edition_cao import EditionCAO
    app = QApplication.instance() or QApplication([])
    selection = fm.SelectionNommee("Orientation", [], points=[fm.PointRetenu(i, tuple(p))
                                                             for i, p in enumerate(LOCAL, 1)])
    o = SimpleNamespace(modele=SimpleNamespace(selections=[selection], definitions={}, calcul=ca.Calcul()),
                        zone=Mock(), vue=Mock())
    d = DialogueRepere(None, o, None)
    assert d.valeur() is None
    d.local.setChecked(True)
    d.sources.setCurrentIndex(1)
    assert d.valeur() == rp.depuis_points(LOCAL)                # les sommets choisis se lisent O, X, Y
    d.remplir(LOCAL)                                            # ancienne forme : mêmes axes une fois convertie
    np.testing.assert_allclose(rp.base(d.valeur()), rp.base(LOCAL), atol=1e-12)
    d.remplir(rp.depuis_points([[0, 0, 0], [0, 2, 0], [0, 1, 5]]))
    np.testing.assert_allclose(rp.base(d.valeur()), [[0, 1, 0], [0, 0, 1], [1, 0, 0]])
    d.champs[2][2].setText("0")
    assert not d.boutons.button(QDialogButtonBox.Ok).isEnabled()
    d.close()
    edition = SimpleNamespace(o=o, legende=QLabel(), positions=lambda *args: [(0, 0, 0)])
    EditionCAO.physique(edition, dict(charge("CLOAD", "X"), repere=LOCAL), None)
    np.testing.assert_allclose(o.vue.ajouter_symboles.call_args.args[1], [[0, -1, 0]])


# --- recensement (RL5), arbre et trièdres (RL4, VG15, GG29) -----------------------------------

AUTRE = [[0, 0, 0], [0, 1, 0], [0, 0, 1]]


def modele(conditions=(), articulations=(), charges=()):
    return SimpleNamespace(definitions=dict(conditions=list(conditions), articulations=list(articulations)),
                           calcul=SimpleNamespace(charges=list(charges)))


def test_recenser():
    assert rp.recenser(None) == [] and rp.recenser(modele([dict(nom="A")])) == []
    # Mêmes axes et même origine, points Y et Z différents : un seul repère, comme /SKEW/FIX.
    memes_axes = [[1, 2, 3], [-3, 2, 3], [1, 2, 9]]
    r = rp.recenser(modele([dict(nom="V", actif=False, repere=LOCAL)], [dict(nom="P", repere=AUTRE)],
                           [dict(nom="F", repere=memes_axes), dict(nom="G", repere=[AUTRE[0]] * 3)]))
    assert [x["usages"] for x in r] == [[("conditions", 0, "V", False), ("charges", 0, "F", True)],
                                        [("articulations", 0, "P", True)], [("charges", 1, "G", True)]]
    assert [bool(x["erreur"]) for x in r] == [False, False, True]


@pytest.fixture
def onglet(fabrique, etude_cao):  # noqa: F811
    pytest.importorskip("PySide6")
    from bureau.hub_gui_geometrie import OngletGeometrie
    from test_hub_definitions_cao import ressources_d_essai
    cao, chemin = etude_cao
    o = OngletGeometrie(cao, fabrique_zone=fabrique, lancer=False, chemin_modele=chemin,
                        ressources_modele=ressources_d_essai())
    o.afficher(geometrie_deux_cubes())
    yield o
    o.modifie = False
    o.fermer()


def poser(o, rang, repere):
    """Comme la fiche : le repère d'une condition change, puis le modèle est rangé."""
    c = o.branche_modele.definitions.conditions[rang]
    c.pop("repere", None)
    if repere is not None:
        c["repere"] = repere
    o.branche_modele._ranger()


def origines(o):
    """Points d'ancrage des trièdres dessinés (une flèche X′ sur trois)."""
    fleches = [a for a in o.vue._triedres if a.IsA("vtkActor")]
    return [a.GetMapper().GetInputConnection(0, 0).GetProducer().GetInputDataObject(0, 0).GetPoint(0)
            for a in fleches[::3]]


def test_arbre_et_vue_suivent_le_modele(onglet):
    from PySide6.QtCore import Qt
    o, branche = onglet, onglet.reperes
    assert branche.ligne.text(1) == "0" and not o.vue._triedres
    assert branche.ligne.data(0, Qt.CheckStateRole) is None              # rien à cocher
    o.choisir_pieces([1])
    o.branche_modele.ajouter_condition(dc.INIVEL)
    o.branche_modele.ajouter_condition(dc.BCS)
    poser(o, 0, LOCAL)
    assert branche.ligne.childCount() == 1 and origines(o) == [(1, 2, 3)]
    poser(o, 1, LOCAL)                                                   # partagé : une ligne, deux noms
    assert branche.ligne.childCount() == 1 and ", " in branche.ligne.child(0).text(0)
    poser(o, 1, AUTRE)
    assert origines(o) == [(1, 2, 3), (0, 0, 0)]
    for rang in range(o.onglets_arbres.count()):                         # quel que soit l'arbre devant
        o.onglets_arbres.setCurrentIndex(rang)
        o.edition.redessiner()
        assert len(origines(o)) == 2
    branche.ligne.child(0).setCheckState(0, Qt.Unchecked)
    assert origines(o) == [(0, 0, 0)] and branche.ligne.checkState(0) == Qt.PartiallyChecked
    branche.ligne.setCheckState(0, Qt.Unchecked)
    assert not o.vue._triedres
    branche.ligne.setCheckState(0, Qt.Checked)
    assert len(origines(o)) == 2
    poser(o, 0, [AUTRE[0]] * 3)                                          # invalide : listé, pas dessiné
    assert branche.ligne.childCount() == 2 and branche.ligne.child(0).text(1) and len(origines(o)) == 1
    poser(o, 0, None)
    poser(o, 1, None)
    assert branche.ligne.text(1) == "0" and not o.vue._triedres


def test_choisir_ouvrir_et_relire(onglet):
    from PySide6.QtWidgets import QMenu
    o, branche = onglet, onglet.reperes
    o.choisir_pieces([1])
    o.branche_modele.ajouter_condition(dc.INIVEL)
    poser(o, 0, LOCAL)
    o.modele.calcul.charges.append(dict(charge(), nom="Effort", repere=AUTRE))
    o.atelier_calcul.changement()
    o.onglets_arbres.setCurrentIndex(0)
    o.arbre.clearSelection()
    simples = len(o.vue._triedres)
    branche.ligne.child(0).setSelected(True)
    assert len(o.vue._triedres) == simples + 1 and o.choix_vide()        # son nom en plus, aucune entité prise
    menu = QMenu()
    o._actions_geometrie(menu, branche.ligne.child(1))
    menu.actions()[1].trigger()                                          # cadrer
    menu.actions()[0].trigger()                                          # ouvrir la ligne
    assert o.atelier_calcul.cle == ("charges", 0) and o.onglets_arbres.currentIndex() == 3
    o._ligne_double_clic(branche.ligne.child(0), 0)
    assert o.onglets_arbres.currentIndex() == 2 and o.branche_modele.courante[1] == 0
    o.choisir_faces([1])                                                 # un choix dans la vue remplace le repère
    assert len(o.vue._triedres) == simples
    garde = len(origines(o))
    o.vue.ouvrir_geometrie(o.geometrie)                                  # relire la CAO efface tout
    assert not o.vue._triedres
    o._remplir_arbre()
    assert len(origines(o)) == garde == 2
