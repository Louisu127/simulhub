# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_temps.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24)
================================================================================

Tests de vue3d/hub_temps.py (T1–T6) : réglage « Temps affiché » retrouvé dans
les fichiers du calcul, et remplissage des champs de l'onglet (U27).

Constaté par Louis (2026-12-24) : « t = 54 » dans la Vue 3D pour 0,00054 s.
L'étude d'essai reprend les cartes de ce calcul (M8_transition).
================================================================================
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from vue3d import hub_temps as t  # noqa: E402

__version__ = "1.0"

STARTER = """#RADIOSS STARTER
/BEGIN
M8_transition
      2025         0
                  Mg                  mm                   s
                  Mg                  mm                  {unite}
/END
"""
ENGINE = """/RUN/M8_transition/1
{fin}
/ANIM/DT
# Tstart   Tfreq
{demande}
/ANIM/VECT/DISP
/TFILE/4
1e-06
"""


def _etude(racine: Path, demande="0 1e-05", fin="0.001", unite="s") -> Path:
    """Étude rangée comme dans SimulHub ; rend le chemin du .vtkhdf (non créé)."""
    for dossier in ("_simulhub", "modele", "resultats/vtkhdf"):
        (racine / dossier).mkdir(parents=True)
    modele = racine / "modele"
    (modele / "M8_0000.rad").write_text(STARTER.format(unite=unite), encoding="latin-1")
    (modele / "M8_0001.rad").write_text(ENGINE.format(demande=demande, fin=fin), encoding="latin-1")
    return racine / "resultats" / "vtkhdf" / "M8.vtkhdf"


def _animations(dossier: Path, temps: list[float]) -> None:
    for rang, valeur in enumerate(temps, start=1):
        (dossier / f"M8A{rang:03d}").write_bytes(struct.pack(">if", t.ENTETE_ANIMATION, valeur))


def _pas(nombre: int) -> list[float]:
    return [float(rang) for rang in range(nombre)]


def test_depuis_le_fichier_engine(tmp_path):
    """Le cas de Louis : 101 pas, /ANIM/DT toutes les 1e-5 s."""
    reglage = t.proposer(_etude(tmp_path / "e"), _pas(101))
    assert (reglage.origine, reglage.echelle, reglage.unite) == (0.0, 1e-5, "s")
    assert "M8_0001.rad" in reglage.message
    assert (54 - reglage.origine) * reglage.echelle == pytest.approx(5.4e-4)


def test_debut_non_nul_et_exposant_fortran(tmp_path):
    """Animations à partir de 0,002 : le pas 0 doit afficher 0,002."""
    reglage = t.proposer(_etude(tmp_path / "e", "2.D-3 5.D-4", "0.01"), _pas(17))
    assert (0 - reglage.origine) * reglage.echelle == pytest.approx(2e-3)
    assert (4 - reglage.origine) * reglage.echelle == pytest.approx(4e-3)


def test_animations_preferees_au_fichier_engine(tmp_path):
    """T2 : le temps écrit par le solveur l'emporte sur l'intervalle demandé."""
    chemin = _etude(tmp_path / "e")
    _animations(tmp_path / "e" / "modele", [0.0, 2e-5, 4e-5])
    reglage = t.proposer(chemin, _pas(3))
    assert reglage.echelle == 2e-5 and "M8A001" in reglage.message


def test_animations_incompletes_ignorees(tmp_path):
    """T2 : deux animations pour trois pas ne prouvent rien, /ANIM/DT sert."""
    chemin = _etude(tmp_path / "e")
    _animations(tmp_path / "e" / "modele", [0.0, 2e-5])
    assert t.proposer(chemin, _pas(3)).echelle == 1e-5


@pytest.mark.parametrize("temps", [[0.0, 1e-5, 5e-5], [0.0, 0.0, 0.0], [2e-5, 1e-5, 0.0]])
def test_temps_irreguliers_sans_reglage(tmp_path, temps):
    """T4 : une échelle unique mentirait, rien n'est rempli et c'est dit."""
    chemin = _etude(tmp_path / "e")
    _animations(tmp_path / "e" / "modele", temps)
    reglage = t.proposer(chemin, _pas(3))
    assert reglage.echelle is None and reglage.message


def test_reprise_de_calcul_ecartee(tmp_path):
    """T2 : avec un _0002.rad, l'intervalle a pu changer en route."""
    chemin = _etude(tmp_path / "e")
    (tmp_path / "e" / "modele" / "M8_0002.rad").write_text("/RUN/M8/2\n0.002\n")
    assert t.proposer(chemin, _pas(101)).echelle is None


@pytest.mark.parametrize("demande, nombre", [("0 1e-05", 200), ("0 0", 5), ("0", 5), ("a b", 5)])
def test_fichier_engine_incoherent(tmp_path, demande, nombre):
    """T2, T3 : plus de pas que /RUN n'en permet, ou carte inutilisable."""
    reglage = t.proposer(_etude(tmp_path / "e", demande), _pas(nombre))
    assert reglage.echelle is None and reglage.message


def test_unite_numerique_laissee_vide(tmp_path):
    """T6 : /BEGIN accepte un facteur à la place d'une unité."""
    reglage = t.proposer(_etude(tmp_path / "e", unite="1"), _pas(101))
    assert reglage.unite == "" and reglage.echelle == 1e-5


def test_fichiers_absents_ou_dans_une_autre_etude(tmp_path):
    """T5 : le calcul du même nom d'une étude voisine ne sert jamais."""
    _etude(tmp_path / "voisine")
    vtkhdf = tmp_path / "ici" / "M8.vtkhdf"
    vtkhdf.parent.mkdir()
    reglage = t.proposer(vtkhdf, _pas(101))
    assert reglage.echelle is None and reglage.message


def test_deux_calculs_du_meme_nom_dans_l_etude(tmp_path):
    """T5 : aucun choix entre deux dossiers possibles."""
    chemin = _etude(tmp_path / "e")
    (tmp_path / "e" / "calcul").mkdir()
    (tmp_path / "e" / "calcul" / "M8_0001.rad").write_text(ENGINE.format(demande="0 1", fin="9"))
    assert t.proposer(chemin, _pas(5)).echelle is None


@pytest.mark.parametrize("temps", [[0.0], [0.0, 1e-5, 2e-5]])
def test_question_sans_objet(tmp_path, temps):
    """Un seul pas, ou vrais temps déjà dans le fichier : ni réglage ni message."""
    assert t.proposer(_etude(tmp_path / "e"), temps) == t.ReglageTemps()


def test_onglet_rempli_a_l_ouverture(tmp_path):
    """U27 : les trois champs, l'étiquette du lecteur et la provenance."""
    pytest.importorskip("h5py")
    pytest.importorskip("vtkmodules.vtkIOHDF")
    pytest.importorskip("PySide6")
    import subprocess
    from PySide6.QtWidgets import QApplication, QWidget
    from vtkmodules.vtkRenderingCore import vtkRenderWindow
    from bureau import hub_gui_vue3d as g
    _application = QApplication.instance() or QApplication([])
    chemin = _etude(tmp_path / "e")
    # Vraie conversion de deux animations de Kitware, puis fichiers bruts retirés.
    donnees = RACINE / "outils/VTKHDF/openradioss-to-vtkhdf/testing/data"
    brutes = tmp_path / "brutes"
    brutes.mkdir()
    for nom in ("cube_TYPE7A001", "cube_TYPE7A684"):
        (brutes / nom).write_bytes((donnees / nom).read_bytes())
    subprocess.run([sys.executable, str(RACINE / "outils/VTKHDF/AnimToVTKHDF.py"), str(brutes),
                    str(chemin.parent), chemin.name], check=True, capture_output=True, timeout=120)
    fenetre = vtkRenderWindow()
    fenetre.SetOffScreenRendering(1)
    onglet = g.OngletVue3D(chemin, fabrique_zone=lambda: g.ZoneRendu(
        widget=QWidget(), fenetre=fenetre, rendre=lambda: None, fermer=lambda: None))
    try:
        assert onglet.saisie_echelle.text() == "1e-05" and onglet.saisie_unite.text() == "s"
        assert "M8_0001.rad" in onglet.source_temps.text()
        onglet.aller_au_pas(1)
        assert "1e-05 s" in onglet.etiquette_temps.text()
        onglet.saisie_echelle.setText("0.01")                 # reste modifiable
        onglet._temps_regle()
        assert "0.01 s" in onglet.etiquette_temps.text()
    finally:
        onglet.close()
