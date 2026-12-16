# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_gui_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-16)
================================================================================
Tests de la page Vue 3D de bureau (hub_gui_vue3d, U1–U9) et de son
raccordement dans la fenêtre principale (G28, I19).

Le rendu OpenGL n'est PAS testé : chaque onglet reçoit une zone de rendu
factice (fenêtre VTK hors écran, aucun Render()). Ce qui est vérifié, c'est
que les réglages arrivent à la vue (vue3d/hub_vue3d), que l'affichage est
redemandé, et les règles d'ouverture et de fermeture. Le rendu se vérifie à
la main sur le poste réel.

Ignoré sans VTK, sauf le test U2 (import sans VTK) qui tourne toujours.
Plateforme Qt « offscreen » ; aucune boîte modale réelle (fixture
`sans_dialogue`, comme dans test_hub_gui).
================================================================================
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget  # noqa: E402

from bureau import hub_gui_vue3d as g  # noqa: E402

__version__ = "1.0"

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "jeux_essai" / "vue3d" / "Impact.vtkhdf"


@pytest.fixture(scope="session")
def application():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def sans_dialogue(monkeypatch):
    """Les boîtes modales sont enregistrées au lieu d'être ouvertes."""
    vues = []

    def boite(*args, **_kwargs):
        vues.append((args[1] if len(args) > 1 else "", args[2] if len(args) > 2 else ""))
        return QMessageBox.Ok

    monkeypatch.setattr(QMessageBox, "warning", boite)
    return vues


class ZoneFactice:
    """Remplace le widget VTK : fenêtre hors écran, rendus comptés."""

    def __init__(self):
        from vtkmodules.vtkRenderingCore import vtkRenderWindow
        self.fenetre = vtkRenderWindow()
        self.fenetre.SetOffScreenRendering(1)
        self.rendus = 0
        self.fermee = False

    def zone(self) -> g.ZoneRendu:
        def rendre():
            self.rendus += 1

        def fermer():
            self.fermee = True

        return g.ZoneRendu(widget=QWidget(), fenetre=self.fenetre, rendre=rendre, fermer=fermer)


@pytest.fixture
def zones():
    """Liste des zones factices créées, dans l'ordre des onglets."""
    pytest.importorskip("vtkmodules.vtkIOHDF")
    return []


@pytest.fixture
def page(application, zones):
    page = g.PageVue3D()

    def fabrique():
        zone = ZoneFactice()
        zones.append(zone)
        return zone.zone()

    page.fabrique_zone = fabrique
    yield page
    page.fermer_tout()
    page.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture
def onglet(page):
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    onglet = page.ouvrir(FICHIER)
    assert onglet is not None
    return onglet


# --- U2 : importer le module ne charge pas VTK --------------------------------------

def test_importer_la_page_ne_charge_pas_vtk():
    """U2 : SimulHub démarre sans VTK. Vérifié dans un Python neuf."""
    code = ("import sys; import bureau.hub_gui_vue3d; "
            "print(any(m.startswith(('vtkmodules', 'vue3d.')) for m in sys.modules))")
    sortie = subprocess.run([sys.executable, "-c", code], cwd=RACINE, capture_output=True,
                            text=True, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
                            check=True)
    assert sortie.stdout.strip() == "False"


def test_sans_vtk_un_message_et_aucun_onglet(application, monkeypatch, sans_dialogue):
    """U2 : sans VTK, ouvrir dit quoi installer, sans planter."""
    # Import impossible : entrée None dans sys.modules, et attribut retiré du
    # paquet (sinon « from vue3d import hub_vue3d » le retrouverait là si un
    # autre test l'a déjà importé).
    import vue3d
    monkeypatch.setitem(sys.modules, "vue3d.hub_vue3d", None)
    monkeypatch.delattr(vue3d, "hub_vue3d", raising=False)
    page = g.PageVue3D()
    assert page.ouvrir(FICHIER) is None
    assert page.nombre() == 0
    assert "Installer_dependances.bat" in sans_dialogue[-1][1]


# --- page : ouverture et fermeture --------------------------------------------------

def test_page_vide(page):
    assert page.nombre() == 0
    assert not page.aucun_fichier.isHidden()
    assert page.onglets.isHidden()


def test_ouverture_remplit_l_onglet(page, onglet):
    assert page.nombre() == 1 and page.aucun_fichier.isHidden()
    assert onglet.liste_pieces.count() == 4
    assert onglet.choix_champ.count() == 1 + len(onglet.vue.champs())    # + couleur unie
    assert (onglet.curseur_pas.minimum(), onglet.curseur_pas.maximum()) == (0, 1)
    assert onglet.zone.widget is not None


def test_meme_fichier_jamais_deux_fois(page, onglet, zones):
    """U5."""
    assert page.ouvrir(FICHIER) is onglet
    assert page.nombre() == 1 and len(zones) == 1


def test_fichier_absent(page, sans_dialogue, tmp_path):
    """Cas limite : message, aucun onglet."""
    assert page.ouvrir(tmp_path / "absent.vtkhdf") is None
    assert page.nombre() == 0
    assert sans_dialogue and "introuvable" in sans_dialogue[-1][1]


def test_fichier_illisible(page, sans_dialogue, tmp_path):
    faux = tmp_path / "faux.vtkhdf"
    faux.write_bytes(b"pas du HDF5")
    assert page.ouvrir(faux) is None
    assert page.nombre() == 0


def test_fermer_libere_la_fenetre_opengl(page, onglet, zones):
    """U6 : la zone est fermée avant que l'onglet ne disparaisse."""
    page.fermer_onglet(0)
    assert zones[0].fermee
    assert page.nombre() == 0 and not page.aucun_fichier.isHidden()


def test_nombre_change_signale(page, zones):
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    recus = []
    page.nombre_change.connect(recus.append)
    page.ouvrir(FICHIER)
    page.fermer_tout()
    assert recus == [1, 0]


# --- onglet : les réglages arrivent à la vue (U1) -----------------------------------

def test_champ_choisi(onglet, zones):
    rendus = zones[0].rendus
    index = onglet.choix_champ.findData("point:Velocity")
    onglet.choix_champ.setCurrentIndex(index)
    assert onglet.vue.champ.cle == "point:Velocity"
    assert zones[0].rendus == rendus + 1                     # U4 : rendu redemandé
    assert onglet.etiquette_plage.text() != "—"


def test_couleur_unie(onglet):
    onglet.choix_champ.setCurrentIndex(onglet.choix_champ.findData("point:Velocity"))
    onglet.choix_champ.setCurrentIndex(0)
    assert onglet.vue.champ is None
    assert onglet.etiquette_plage.text() == "—"


def test_pas_choisi_curseur_et_saisie_suivent(onglet):
    onglet.saisie_pas.setValue(1)
    assert onglet.vue.pas == 1
    assert onglet.curseur_pas.value() == 1
    assert "pas 1 sur 1" in onglet.etiquette_temps.text()


def test_curseur_lit_au_relachement(onglet):
    """U7 : pas de lecture pendant le glissement."""
    assert not onglet.curseur_pas.hasTracking()
    assert not onglet.saisie_pas.keyboardTracking()


def test_meme_pas_ne_relit_pas(onglet, monkeypatch):
    """Cas limite : redemander le pas courant ne relit pas le fichier."""
    appels = []
    monkeypatch.setattr(onglet.vue, "choisir_pas", lambda p: appels.append(p))
    onglet._pas_choisi(onglet.vue.pas)
    assert appels == []


def test_piece_decochee_masquee(onglet):
    element = onglet.liste_pieces.item(0)
    element.setCheckState(Qt.Unchecked)
    piece = next(p for p in onglet.vue.pieces if p.nom == element.text())
    assert not piece.visible
    assert not piece.acteur.GetVisibility()


def test_erodes(onglet):
    onglet.case_erodes.setChecked(False)
    assert onglet.vue.eroder is False


def test_coupe(onglet):
    assert not onglet.curseur_coupe.isEnabled()              # sans coupe
    onglet.choix_coupe.setCurrentIndex(onglet.choix_coupe.findData("x"))
    assert onglet.vue.axe_coupe == "x"
    assert onglet.curseur_coupe.isEnabled() and onglet.case_inverser.isEnabled()
    onglet.curseur_coupe.setValue(30)
    assert onglet.vue.position_coupe == pytest.approx(0.30)
    onglet.case_inverser.setChecked(True)
    assert onglet.vue.inverser_coupe
    onglet.choix_coupe.setCurrentIndex(0)
    assert onglet.vue.axe_coupe == "" and not onglet.curseur_coupe.isEnabled()


def test_mesure_affichee(onglet):
    """U8 : durées de lecture et d'affichage visibles."""
    assert "Lecture" in onglet.etiquette_mesure.text()
    assert "affichage" in onglet.etiquette_mesure.text()


# --- raccordement dans SimulHub (G28, I19) -------------------------------------------

def test_vtkhdf_ouvert_dans_la_page_par_defaut(application, tmp_path, zones):
    """I19 + G28 : double-clic sur un .vtkhdf, aucun processus, la page s'ouvre."""
    if not FICHIER.is_file():
        pytest.skip("jeu d'essai absent")
    from bureau import hub_gui, hub_theme
    from coeur.hub_core import charger_configuration

    texte = (RACINE / "hub_config.ini").read_text(encoding="utf-8")
    etudes = tmp_path / "etudes"
    texte = texte.replace("r1 = {disque}\\Documents\\Simulations", f"r1 = {etudes.as_posix()}")
    (tmp_path / "hub_config.ini").write_text(texte, encoding="utf-8")
    etude = etudes / "P" / "E"
    (etude / "resultats").mkdir(parents=True)
    shutil.copy(FICHIER, etude / "resultats" / "E.vtkhdf")
    config = charger_configuration(tmp_path / "hub_config.ini")
    assert config.outils["vue3d"].interne == "vue3d"
    assert config.etape("vtkhdf_animation").outil_defaut == "vue3d"

    hub_theme.appliquer(application, "clair")
    fenetre = hub_gui.FenetreSimulHub(config)
    try:
        def fabrique():
            zone = ZoneFactice()
            zones.append(zone)
            return zone.zone()
        fenetre.page_vue3d.fabrique_zone = fabrique
        lances = []
        import bureau.hub_gui as module
        original = module.ouvrir_fichier
        module.ouvrir_fichier = lambda *a, **k: lances.append(a) or ""
        try:
            from coeur.hub_core import Fichier
            fichier = Fichier(chemin=etude / "resultats" / "E.vtkhdf", etape="vtkhdf_animation",
                              base="E", index=None, taille=1, horodatage=0.0)
            fenetre.ouvrir(fichier, None)
        finally:
            module.ouvrir_fichier = original
        assert lances == []                                  # aucune commande lancée
        assert fenetre.pages.currentIndex() == fenetre.PAGE_VUE3D
        assert fenetre.page_vue3d.nombre() == 1
        assert fenetre.boutons_pages[fenetre.PAGE_VUE3D].text() == "Vue 3D · 1"
    finally:
        fenetre.page_vue3d.fermer_tout()
        fenetre.hide()
        fenetre.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
