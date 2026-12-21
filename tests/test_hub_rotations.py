# -*- coding: utf-8 -*-
"""SimulHub — rotations des points de référence RBODY.
VERSION : 1.0 (2026-12-21)
"""
import json
import os

import pytest

from mailleur import hub_calcul as ca, hub_definitions_cao as dc
from mailleur import hub_export_rad as ex, hub_fichier_modele as fm
from test_hub_export_rad import charge, solide
from test_hub_reperes import LOCAL

__version__ = "1.0"


def corps():
    return dc.Definitions(references=[dc.reference("Pivot")],
                          rigides=[dc.rigide("Corps", dc.RBODY, "Pivot", ["Appui"])])


def effort(genre, **options):
    return dict(charge(genre, "X"), selection="Pivot", **options)


def generer(dossier, definitions, *charges):
    chemin = dossier / "cas.shm"
    appui = fm.SelectionNommee("Appui", [fm.FaceRetenue(1)])
    return ex.generer(chemin, solide(), {2: "Bloc"}, [appui], definitions, None,
                      ca.Calcul(provisoire=True, charges=list(charges)), ex.empreintes(chemin))


@pytest.mark.parametrize("genre,carte", [("MOMENT", "CLOAD"), ("ANGLE", "IMPDISP"),
                                        ("VITROT", "IMPVEL"), ("ACCROT", "IMPACC")])
def test_export(tmp_path, genre, carte):
    d = corps()
    options = {} if genre == "MOMENT" else dict(debut=".0001", arret="5e-4")
    r = generer(tmp_path, d, effort(carte, repere=LOCAL), effort(genre, repere=LOCAL, **options))
    texte = r.copie.read_text(encoding="latin-1")
    assert "/RBODY/1" in texte and texte.count("/SKEW/FIX/") == 1
    translation = texte.split(f"/{carte}/1\n")[1].splitlines()[1]
    lignes = texte.split(f"/{carte}/2\n")[1].splitlines()
    assert translation[:30] == f"{1:10}{'X':>10}{1:10}"
    assert lignes[1][:30] == f"{2:10}{'XX':>10}{1:10}"
    assert lignes[1][40:50] == translation[40:50]
    if options:
        assert list(map(float, lignes[2].split())) == [1, 1, .0001, .0005]
    assert f"/{carte}/" not in r.moteur.read_text()


def test_vitesse_initiale(tmp_path):
    d = corps()
    d.conditions = [dc.condition(dc.INIVEL, "V", selection="Pivot", vitesse=("1", "", "")),
                    dc.condition(dc.INIROT, "Omega", selection="Pivot", vitesse=("", "-2,5", "3"), repere=LOCAL)]
    r = generer(tmp_path, d)
    texte = r.copie.read_text(encoding="latin-1")
    assert "/INIVEL/TRA/1" in texte
    champs = texte.split("/INIVEL/ROT/2\n")[1].splitlines()[2]
    assert len(champs) == 80 and champs[:20].isspace()
    assert float(champs[20:40]) == -2.5 and float(champs[40:60]) == 3
    assert int(champs[60:70]) > 0 and int(champs[70:]) == 1
    d.conditions.append(d.conditions[-1])
    assert d.problemes({2}, ["Appui"])


@pytest.mark.parametrize("genre", [dc.RBE2, dc.RBE3, None])
def test_cible_invalide(tmp_path, genre):
    d = corps()
    if genre:
        d.rigides[0]["genre"] = genre
    else:
        d.rigides[0]["actif"] = False
    assert not d.pivots()
    for c in (effort("MOMENT"), charge("ANGLE")):
        with pytest.raises(ValueError, match="RBODY"):
            generer(tmp_path, d, c)
    assert not list(tmp_path.glob("*.rad"))


def test_blocage(tmp_path):
    d = corps()
    d.conditions = [dc.condition(dc.BCS, "Frein", selection="Pivot", ddl=[False]*4+[True, False])]
    with pytest.raises(ValueError, match="incompatible"):
        generer(tmp_path, d, effort("ANGLE", repere=LOCAL))
    generer(tmp_path, d, effort("IMPDISP", repere=LOCAL), effort("ANGLE"))


@pytest.mark.parametrize("initiale", [False, True])
def test_format(tmp_path, initiale):
    cao = tmp_path / "bloc.step"
    cao.write_text("bloc")
    m = fm.nouveau(tmp_path / "cas.shm", cao)
    d = corps()
    if initiale:
        d.conditions = [dc.condition(dc.INIROT, "Omega", selection="Pivot", vitesse=("1", "", ""))]
    else:
        m.calcul.charges = [effort("MOMENT")]
    m.definitions = d.en_dict()
    fm.ecrire(m)
    assert json.loads(m.chemin.read_text(encoding="utf-8"))["version_format"] == 6
    relu = fm.lire(m.chemin)
    assert dc.Definitions.de_dict(relu.definitions).conditions == d.conditions
    assert relu.calcul.charges == m.calcul.charges


def test_dialogue():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QDialogButtonBox
    from bureau.hub_gui_calcul import Charge
    app = QApplication.instance() or QApplication([])
    d = Charge(None, ["Appui", "Pivot"], charge(), pivots=["Pivot"])
    d.grandeur.setCurrentIndex(d.grandeur.findData("MOMENT"))
    assert not d.cible.currentData() and not d.cible.model().item(1).isEnabled()
    assert d.debut.isHidden()
    d.cible.setCurrentIndex(2)
    d.grandeur.setCurrentIndex(d.grandeur.findData("VITROT"))
    assert not d.debut.isHidden()
    d.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    assert d.resultat["genre"] == "VITROT" and d.resultat["selection"] == "Pivot"


def test_symbole():
    pytest.importorskip("vtkmodules")
    from vue3d.hub_edition_cao import symboles
    acteur = symboles([[1, 2, 3]], [[0, 0, -1]], 1, (1, 0, 1), rotation=True)
    acteur.GetMapper().Update()
    x, X, y, Y, z, Z = acteur.GetBounds()
    assert x < 1 < X and y < 2 < Y and Z-z < .3


def test_vitesse_sur_axe_bloque(tmp_path):
    d = corps()
    d.conditions = [dc.condition(dc.INIROT, "Omega", selection="Pivot", vitesse=("1", "", ""), repere=LOCAL),
                    dc.condition(dc.BCS, "Frein", selection="Pivot", ddl=[False]*4+[True, False])]
    with pytest.raises(ValueError, match="incompatible"):
        generer(tmp_path, d)
    assert not list(tmp_path.glob("*.rad"))
    d.conditions[0]["vitesse"] = ["", "2", ""]
    generer(tmp_path, d)
