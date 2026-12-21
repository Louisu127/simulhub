# -*- coding: utf-8 -*-
"""SimulHub — mouvements imposés en translation et périodes d’activation.
VERSION : 1.0 (2026-12-21)
"""
import json

import pytest

from mailleur import hub_calcul as ca, hub_fichier_modele as fm, hub_definitions_cao as dc
from test_hub_export_rad import charge
from test_hub_reperes import LOCAL, generer

__version__ = "1.0"


@pytest.mark.parametrize("genre", ["IMPACC", "IMPDISP", "IMPVEL"])
def test_export_et_relecture(tmp_path, genre):
    cao = tmp_path / "bloc.step"
    cao.write_text("bloc")
    modele = fm.nouveau(tmp_path / "modele.shm", cao)
    c = dict(charge(genre, "X"), debut="0,0002", arret="6e-4", repere=LOCAL)
    modele.calcul.charges = [c]
    fm.ecrire(modele)
    assert json.loads(modele.chemin.read_text(encoding="utf-8"))["version_format"] == 5
    relu = fm.lire(modele.chemin)
    assert relu.calcul.charges == [c]
    r = generer(tmp_path, [], relu.calcul.charges)
    starter = r.copie.read_text(encoding="latin-1")
    ligne, temps = starter.split(f"/{genre}/1\n")[1].splitlines()[1:3]
    assert len(ligne) == 70 and ligne[:30] == f"{1:10}{'X':>10}{1:10}"
    assert int(ligne[40:50]) > 0 and ligne[50:] == f"{0:10}{0:10}"
    assert len(temps) == 80
    assert [float(temps[i:i+20]) for i in range(0, 80, 20)] == [1, 1, .0002, .0006]
    assert starter.split("/FUNCT/1\n")[1].splitlines()[1:3] == [
        ca.reel(0) * 2, ca.reel(.001) + ca.reel(-50)]
    assert "/GRAV/" not in starter and f"/{genre}/" not in r.moteur.read_text()


@pytest.mark.parametrize("debut,arret", [("-1", "1"), ("0", "0"), ("1e-4", "1e-5"),
                                        ("0.001", "0.002"), ("nan", "1"), ("0", "inf")])
def test_periode_invalide(tmp_path, debut, arret):
    with pytest.raises(ValueError):
        generer(tmp_path, [], [dict(charge("IMPACC"), debut=debut, arret=arret)])
    assert not list(tmp_path.glob("*.rad"))


def test_conflits(tmp_path):
    c = dict(charge("IMPACC", "X"), repere=LOCAL)
    bloc = dc.condition(dc.BCS, "Base", selection="Appui", ddl=[False, True]+[False]*4)
    with pytest.raises(ValueError, match="incompatible"):
        generer(tmp_path, [bloc], [c])
    with pytest.raises(ValueError, match="imposé"):
        generer(tmp_path, [], [c, charge("IMPVEL", "Y")])
    generer(tmp_path, [bloc], [dict(c, actif=False)])


def test_pic_actif():
    c = dict(charge("IMPACC"), courbe="0 100\n0.001 -20\n0.002 -100", debut="0.0008")
    assert ca.pic_courbe(c, "0.001") == pytest.approx((.001, -20))
    assert ca.pic_courbe(dict(c, arret=".00095"), "0.001") == pytest.approx((.00095, -14))
    assert ca.periode(charge("IMPVEL")) == (0, 1e31)
    assert ca.Calcul(charges=[dict(charge("GRAV"), arret="0.1")]).problemes("cas", ["Appui"])


def test_editeur():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QDialogButtonBox
    from bureau.hub_gui_calcul import Charge
    app = QApplication.instance() or QApplication([])
    d = Charge(None, ["Appui"], charge("GRAV"))
    assert d.debut.isHidden()
    d.grandeur.setCurrentIndex(d.grandeur.findData("IMPACC"))
    assert not d.debut.isHidden()
    d.debut.setText("0,0002")
    d.arret.setText("0.0005")
    d.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    assert d.resultat == dict(charge("IMPACC"), debut="0,0002", arret="0.0005")
    d = Charge(None, ["Appui"], d.resultat)
    assert d.arret.text() == "0.0005"
    d.grandeur.setCurrentIndex(d.grandeur.findData("GRAV"))
    d.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    assert d.resultat == charge("GRAV")
