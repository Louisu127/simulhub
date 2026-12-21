# -*- coding: utf-8 -*-
"""SimulHub — RL1 à RL3, repères fixes, édition et génération native.
VERSION : 1.0 (2026-12-21)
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

__version__ = "1.0"

# X local = Y global, Y local = -X global. Y saisi est volontairement oblique.
LOCAL = [[1, 2, 3], [-1, 2, 4], [1, 2, 5]]


def test_axes():
    np.testing.assert_allclose(rp.base(LOCAL), [[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
    np.testing.assert_allclose(rp.base(None), np.eye(3))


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
    assert d.valeur() == LOCAL
    d.champs[2][2].setText("3")
    assert not d.boutons.button(QDialogButtonBox.Ok).isEnabled()
    d.close()
    edition = SimpleNamespace(o=o, legende=QLabel(), positions=lambda *args: [(0, 0, 0)])
    EditionCAO.physique(edition, dict(charge("CLOAD", "X"), repere=LOCAL), None)
    np.testing.assert_allclose(o.vue.ajouter_symboles.call_args.args[1], [[0, -1, 0]])
