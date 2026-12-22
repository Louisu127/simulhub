# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_gui_vue3d.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.10 (2026-12-22 : délai sur les sous-processus, suite sous Windows) ; 1.9 (2026-12-17 : passerelle vers la page Courbes, U24) ; 1.8 (2026-12-17 : établi commun, arbre et sections repliables, U23) ; 1.7 (2026-12-17 : nouvel agencement U20, échelle de couleur, vues) ; 1.6 (2026-12-17 : panneau des courbes, U19) ; 1.5 (2026-12-17 : courbe de la sonde, U17–U18) ; 1.4 (2026-12-17 : lot 4, section Analyse, U14–U16) ; 1.3 (2026-12-17 : repli de codec vidéo, U13 1.4) ; 1.2 (2026-12-16 : vidéo, nouvelle tentative d'envoi ; r2 du .ini
          écrit avec « / ») ; 1.1 (2026-12-16 : lot 3, animation, échelle figée, temps, exports, U10–U13) ; 1.0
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

__version__ = "1.10"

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
                            check=True, timeout=120)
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
    assert len(onglet.lignes_pieces()) == 4
    assert onglet.arbre.groupe("pieces").text(1) == "4"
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
    element = onglet.lignes_pieces()[0]
    element.setCheckState(0, Qt.Unchecked)
    piece = next(p for p in onglet.vue.pieces if p.nom == element.text(0))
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
    # r2 (étude exemple, .ini 4.7) : même dossier, écrit avec « / » pour que
    # le .ini de bureau se charge aussi sous Linux (I20 refuse l'antislash).
    texte = texte.replace("r2 = {simulhub}\\exemples", "r2 = {simulhub}/exemples")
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


# =============================================================================
# VERSION 1.1 — lot 3 : animation, échelle figée, temps, exports
# =============================================================================

import numpy as np  # noqa: E402

from PySide6.QtWidgets import QFileDialog, QProgressDialog  # noqa: E402


def _images(n=3, largeur=64, hauteur=48):
    return [np.full((hauteur, largeur, 3), 40 * i, dtype=np.uint8) for i in range(n)]


def _encodeur_ou_saut():
    try:
        g.codec_video()
    except g.ErreurVideo as erreur:
        pytest.skip(f"pas d'encodeur vidéo ici : {erreur}")


# --- vidéo seule -------------------------------------------------------------------

def test_enregistreur_video_ecrit_un_mp4(application, tmp_path):
    _encodeur_ou_saut()
    chemin = tmp_path / "essai.mp4"
    video = g.EnregistreurVideo(chemin, 64, 48, 10)
    for image in _images(5):
        video.ajouter(image)
    video.terminer()
    assert video.nombre == 5
    # video.chemin : le fichier réellement écrit (autre nom après un repli de
    # codec, U13 1.4, ce qui arrive sous Windows).
    assert video.chemin.is_file() and video.chemin.stat().st_size > 0
    assert video.chemin.read_bytes()[4:8] == b"ftyp"          # conteneur MP4


def _codec_qui_marche_deux_fois(monkeypatch):
    """Deux codecs annoncés, le premier en panne : reproduit sous Linux le cas
    de Windows, où H.264 est annoncé mais ne prend jamais la première image.
    Le même codec est annoncé deux fois pour marcher sur tout poste."""
    codec = g.codecs_video()[-1]
    monkeypatch.setattr(g, "codecs_video", lambda: [codec, codec])
    vrai = g.EnregistreurVideo._envoyer

    def envoyer(self, trame, delai_ms):
        if self._essai == 1:
            raise g.ErreurVideo("L'encodeur vidéo ne répond plus.")
        return vrai(self, trame, delai_ms)
    monkeypatch.setattr(g.EnregistreurVideo, "_envoyer", envoyer)


def test_repli_sur_le_codec_suivant_si_le_premier_ne_prend_rien(application, tmp_path,
                                                                 monkeypatch):
    """U13 (1.4) : premier codec en panne -> vidéo écrite avec le suivant."""
    _encodeur_ou_saut()
    _codec_qui_marche_deux_fois(monkeypatch)
    video = g.EnregistreurVideo(tmp_path / "essai.mp4", 64, 48, 10)
    for image in _images(3):
        video.ajouter(image)
    video.terminer()
    assert video.nombre == 3 and video._essai == 2
    assert video.chemin.name == "essai_essai2.mp4"
    assert video.chemin.read_bytes()[4:8] == b"ftyp"


def test_pas_de_repli_sans_autre_codec(application, tmp_path, monkeypatch):
    """Cas limite : un seul codec, en panne -> l'erreur remonte, pas de boucle."""
    _encodeur_ou_saut()
    codec = g.codecs_video()[-1]
    monkeypatch.setattr(g, "codecs_video", lambda: [codec])

    def panne(self, trame, delai_ms):
        raise g.ErreurVideo("L'encodeur vidéo ne répond plus.")
    monkeypatch.setattr(g.EnregistreurVideo, "_envoyer", panne)
    video = g.EnregistreurVideo(tmp_path / "essai.mp4", 64, 48, 10)
    with pytest.raises(g.ErreurVideo):
        video.ajouter(_images(1)[0])
    video._abandonner()


@pytest.mark.parametrize("largeur, hauteur, ips", [(63, 48, 10), (64, 0, 10), (64, 48, 0)])
def test_enregistreur_video_refuse_les_reglages_impossibles(application, tmp_path,
                                                            largeur, hauteur, ips):
    """Cas limite : taille impaire ou nulle, cadence nulle."""
    _encodeur_ou_saut()
    with pytest.raises(g.ErreurVideo):
        g.EnregistreurVideo(tmp_path / "x.mp4", largeur, hauteur, ips)


# --- animation (U10) -----------------------------------------------------------------

def test_animation_avance_puis_s_arrete(onglet):
    onglet.aller_au_pas(0)
    onglet.bouton_lire.setChecked(True)
    assert onglet.minuterie.isActive() and onglet.bouton_lire.text() == "Pause"
    onglet._tic()
    assert onglet.vue.pas == 1
    onglet._tic()                                            # dernier pas dépassé
    assert not onglet.minuterie.isActive() and not onglet.bouton_lire.isChecked()
    assert onglet.vue.pas == 1


def test_animation_en_boucle(onglet):
    onglet.case_boucle.setChecked(True)
    onglet.aller_au_pas(1)
    onglet.bouton_lire.setChecked(True)
    onglet._tic()
    assert onglet.vue.pas == 0 and onglet.minuterie.isActive()
    onglet.arreter_animation()


def test_lire_depuis_le_dernier_pas_repart_du_debut(onglet):
    onglet.aller_au_pas(1)
    onglet.bouton_lire.setChecked(True)
    assert onglet.vue.pas == 0
    onglet.arreter_animation()


def test_cadence(onglet):
    onglet.bouton_lire.setChecked(True)
    onglet.saisie_ips.setValue(10)
    assert onglet.minuterie.interval() == 100
    onglet.arreter_animation()


def test_fermer_arrete_l_animation(page, onglet):
    onglet.bouton_lire.setChecked(True)
    page.fermer_onglet(0)
    assert not onglet.minuterie.isActive()


# --- échelle figée, temps, incrustations -------------------------------------------

def test_echelle_figee_part_de_l_echelle_affichee(onglet):
    onglet.choix_champ.setCurrentIndex(onglet.choix_champ.findData("point:Velocity"))
    plage = onglet.vue.plage
    onglet.case_plage.setChecked(True)
    assert onglet.vue.plage_figee == pytest.approx(plage, rel=1e-5)
    assert "(figée)" in onglet.etiquette_plage.text()
    onglet.saisie_min.setText("0")
    onglet.saisie_max.setText("5e4")
    onglet._plage_choisie()
    assert onglet.vue.plage_figee == (0.0, 5e4) and onglet.vue.plage == (0.0, 5e4)
    onglet.case_plage.setChecked(False)
    assert onglet.vue.plage_figee is None


def test_echelle_figee_inversee_refusee(onglet):
    """Cas limite : bas >= haut, rien n'est appliqué, un message le dit."""
    onglet.case_plage.setChecked(True)
    avant = onglet.vue.plage_figee
    onglet.saisie_min.setText("10")
    onglet.saisie_max.setText("1")
    onglet._plage_choisie()
    assert onglet.vue.plage_figee == avant
    assert not onglet.message_couleurs.isHidden()          # 1.7 : message dans la section Échelle


def test_temps_affiche_regle(onglet):
    onglet.saisie_echelle.setText("1000")
    onglet.saisie_unite.setText("ms")
    onglet._temps_regle()
    assert onglet.vue.echelle_temps == 1000 and onglet.vue.unite_temps == "ms"
    assert "ms" in onglet.etiquette_temps.text()
    assert onglet.message_temps.isHidden()


@pytest.mark.parametrize("echelle", ["0", "abc", ""])
def test_temps_echelle_invalide(onglet, echelle):
    """Cas limite P9 : message, réglage précédent gardé."""
    onglet.saisie_echelle.setText(echelle)
    onglet._temps_regle()
    assert onglet.vue.echelle_temps == 1.0
    assert not onglet.message_temps.isHidden()


def test_virgule_decimale_acceptee(onglet):
    onglet.saisie_origine.setText("0,5")
    onglet._temps_regle()
    assert onglet.vue.origine_temps == 0.5


def test_titre_et_incrustations(onglet):
    assert onglet.vue.barre is not None                     # le bureau les demande (P10)
    onglet.saisie_titre.setText("Essai 3")
    onglet._titre_choisi()
    assert onglet.vue.titre == "Essai 3" and "Essai 3" in onglet.vue.texte.GetInput()
    onglet.case_incrustations.setChecked(False)
    assert not onglet.vue.texte.GetVisibility()


# --- exports (U11 à U13) -------------------------------------------------------------

@pytest.fixture
def destination(monkeypatch, tmp_path):
    """Remplace la boîte « Enregistrer sous » : rend le chemin choisi."""
    choix = {"chemin": ""}
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *a, **k: (choix["chemin"], ""))
    return choix


def test_capture_png_ecrite_sans_ecraser(onglet, destination, monkeypatch, tmp_path,
                                         sans_dialogue):
    monkeypatch.setattr(onglet.vue, "png", lambda facteur=1: b"\x89PNG-essai")
    destination["chemin"] = str(tmp_path / "vue")              # suffixe ajouté
    ecrit = onglet.exporter_png()
    assert ecrit == (tmp_path / "vue.png").resolve()
    assert ecrit.read_bytes() == b"\x89PNG-essai"
    monkeypatch.setattr(onglet.vue, "png", lambda facteur=1: b"autre")
    assert onglet.exporter_png() is None                     # U11 : jamais d'écrasement
    assert ecrit.read_bytes() == b"\x89PNG-essai"
    assert "écrase" in sans_dialogue[-1][1]


def test_capture_png_annulee(onglet, destination, tmp_path):
    destination["chemin"] = ""
    assert onglet.exporter_png() is None
    assert list(tmp_path.iterdir()) == []


def test_video_mp4_ecrite_et_pas_retabli(onglet, destination, monkeypatch, tmp_path):
    """U11 à U13 : vidéo écrite, dossier temporaire supprimé, pas rétabli."""
    _encodeur_ou_saut()
    temporaire = tmp_path / "temporaire"
    monkeypatch.setattr(g.tempfile, "mkdtemp", lambda **k: (temporaire.mkdir() or str(temporaire)))
    images = iter(_images(onglet.dernier_pas() + 1))
    monkeypatch.setattr(onglet.vue, "capture", lambda facteur=1: next(images))
    onglet.aller_au_pas(1)
    destination["chemin"] = str(tmp_path / "film.mp4")
    ecrit = onglet.exporter_video()
    assert ecrit is not None and ecrit.stat().st_size > 0
    assert not temporaire.exists()
    assert onglet.vue.pas == 1


def test_video_annulee_n_ecrit_rien(onglet, destination, monkeypatch, tmp_path):
    temporaire = tmp_path / "temporaire"
    monkeypatch.setattr(g.tempfile, "mkdtemp", lambda **k: (temporaire.mkdir() or str(temporaire)))
    monkeypatch.setattr(QProgressDialog, "wasCanceled", lambda self: True)
    destination["chemin"] = str(tmp_path / "film.mp4")
    assert onglet.exporter_video() is None
    assert not (tmp_path / "film.mp4").exists() and not temporaire.exists()
    assert onglet.vue.pas == 0


def test_video_vers_un_fichier_existant_refusee(onglet, destination, tmp_path, sans_dialogue):
    """U11 : refusé AVANT d'encoder quoi que ce soit."""
    existant = tmp_path / "film.mp4"
    existant.write_bytes(b"ancien")
    destination["chemin"] = str(existant)
    assert onglet.exporter_video() is None
    assert existant.read_bytes() == b"ancien"


# --- VERSION 1.4 : section Analyse (U14–U16) -------------------------------------------

TENSEUR = "cellule:Strs Intg Point111  _3D"


def _choisir_champ(onglet, cle):
    onglet.choix_champ.setCurrentIndex(onglet.choix_champ.findData(cle))


def test_composantes_suivent_le_champ(onglet):
    """U16 : liste refaite au changement de champ, grisée pour un scalaire."""
    _choisir_champ(onglet, TENSEUR)
    assert onglet.choix_composante.isEnabled()
    assert onglet.choix_composante.currentData() == "vm"
    onglet.choix_composante.setCurrentIndex(onglet.choix_composante.findData("pression"))
    assert onglet.vue.composante_affichee() == "pression"
    _choisir_champ(onglet, "cellule:Part_ID")
    assert onglet.choix_composante.count() == 0 and not onglet.choix_composante.isEnabled()


def test_deformee_transmise_a_la_vue(onglet):
    assert onglet.saisie_deformee.isEnabled()          # Impact.vtkhdf a Displacement
    onglet.saisie_deformee.setValue(5.0)
    assert onglet.vue.facteur_deformee == 5.0
    assert not onglet.message_analyse.isVisibleTo(onglet)


def test_deformee_refusee_affiche_le_message(onglet, monkeypatch):
    monkeypatch.setattr(onglet.vue, "deformable", lambda: False)
    onglet.saisie_deformee.setValue(2.0)
    assert onglet.vue.facteur_deformee == 1.0
    assert "Displacement" in onglet.message_analyse.text()


def test_sonde_posee_puis_effacee(onglet, zones):
    _choisir_champ(onglet, TENSEUR)
    zones[-1].fenetre.SetSize(400, 300)
    onglet.actualiser(recadrer=True)
    rendus = zones[-1].rendus
    mesure = onglet.sonder_en(200, 150)
    assert mesure is not None
    assert zones[-1].rendus == rendus + 1               # U15 : un rendu, pas de relecture
    assert str(mesure["element"]) in onglet.etiquette_sonde.text()
    assert onglet.bouton_tous_champs.isEnabled()
    onglet.effacer_sonde()
    assert onglet.vue.sonde is None and not onglet.bouton_tous_champs.isEnabled()


def test_clic_sans_glisser_pose_la_sonde(onglet, monkeypatch):
    """U14 : un clic pose la sonde, un glissé non, et rien sans la case."""
    poses = []
    monkeypatch.setattr(onglet, "sonder_en", lambda x, y: poses.append((x, y)))

    class Interacteur:
        def __init__(self, position):
            self.position = position

        def GetEventPosition(self):
            return self.position

    onglet._clic_appuye(Interacteur((100, 100)), "")
    onglet._clic_relache(Interacteur((101, 100)), "")
    assert poses == []                                  # case décochée
    onglet.case_sonde.setChecked(True)
    onglet._clic_appuye(Interacteur((100, 100)), "")
    onglet._clic_relache(Interacteur((102, 99)), "")
    onglet._clic_appuye(Interacteur((100, 100)), "")
    onglet._clic_relache(Interacteur((140, 100)), "")   # glissé : rotation
    assert poses == [(102, 99)]


def test_tous_champs_dans_une_boite(onglet, monkeypatch):
    montres = []
    monkeypatch.setattr(QMessageBox, "information",
                        lambda *args, **k: montres.append(args[2]) or QMessageBox.Ok)
    assert onglet.montrer_tous_champs() == []           # sans sonde : rien
    numero = int(onglet.vue.pieces[[p.nom for p in onglet.vue.pieces].index("Plate_1")]
                 .entree.GetCellData().GetArray("Element_ID").GetTuple1(0))
    onglet.vue.poser_sonde("Plate_1", element=numero)
    valeurs = onglet.montrer_tous_champs()
    assert valeurs and "Strs Intg Point111" in montres[-1]


def test_extremes_listes_et_reperes(onglet):
    _choisir_champ(onglet, TENSEUR)
    assert "Plate_1" in onglet.etiquette_extremes.text()
    onglet.case_extremes.setChecked(True)
    assert onglet.vue.montrer_extremes and onglet.vue._reperes["max"].GetVisibility()
    onglet.case_extremes.setChecked(False)
    assert not onglet.vue._reperes["max"].GetVisibility()


def test_zone_sans_interacteur_ne_casse_pas(onglet):
    """U14, cas limite : la zone factice n'a pas d'interacteur, aucun observateur."""
    assert onglet.zone.fenetre.GetInteractor() is None


# --- VERSION 1.5 : courbe de la sonde (U17, U18) ---------------------------------------

def _sonde_sur_la_plaque(onglet):
    _choisir_champ(onglet, TENSEUR)
    plaque = next(p for p in onglet.vue.pieces if p.nom == "Plate_1")
    numero = int(plaque.entree.GetCellData().GetArray("Element_ID").GetTuple1(5))
    onglet.vue.poser_sonde("Plate_1", element=numero)
    onglet.actualiser()


def test_bouton_courbe_grise_sans_sonde(onglet):
    assert not onglet.bouton_courbe.isEnabled()
    _sonde_sur_la_plaque(onglet)
    assert onglet.bouton_courbe.isEnabled()


def test_courbes_ajoutees_puis_videes(onglet):
    pytest.importorskip("h5py")
    pytest.importorskip("matplotlib")
    _sonde_sur_la_plaque(onglet)
    assert not onglet.graphe.isVisibleTo(onglet)
    assert onglet.tracer_courbe_sonde() is not None
    onglet.choix_composante.setCurrentIndex(onglet.choix_composante.findData("pression"))
    onglet.tracer_courbe_sonde()
    assert len(onglet.graphe.courbes) == 2 and onglet.graphe.isVisibleTo(onglet)
    assert onglet.graphe.liste.count() == 2
    onglet.aller_au_pas(1)
    assert list(onglet.graphe._trait.get_xdata()) == [1.0, 1.0]   # trait au pas affiché
    onglet.graphe.vider()
    assert onglet.graphe.courbes == [] and not onglet.graphe.isVisibleTo(onglet)


# --- VERSION 1.6 : panneau des courbes (U19) ----------------------------------------------

def _courbe(cle, y=(1.0, 2.0)):
    return {"x": [0.0, 1.0], "y": list(y), "libelle": f"long {cle}", "legende": f"court {cle}", "cle": cle}


@pytest.fixture
def panneau(application):
    pytest.importorskip("matplotlib")
    return g.PanneauCourbes()


def test_meme_courbe_remplacee_pas_doublee(panneau):
    panneau.ajouter(_courbe("a"))
    panneau.liste.item(0).setText("mon nom")                     # renommée par l'utilisateur
    panneau.ajouter(_courbe("a", y=(5.0, 6.0)))
    assert len(panneau.courbes) == 1
    assert panneau.courbes[0]["y"] == [5.0, 6.0] and panneau.courbes[0]["nom"] == "mon nom"


def test_couleurs_distinctes_et_courbe_masquee(panneau):
    panneau.ajouter(_courbe("a"))
    panneau.ajouter(_courbe("b"))
    assert panneau.courbes[0]["couleur"] != panneau.courbes[1]["couleur"]
    panneau.liste.item(0).setCheckState(Qt.Unchecked)
    assert not panneau.courbes[0]["visible"]
    axe = panneau._figure.axes[0]
    assert [t.get_text() for t in axe.get_legend().get_texts()] == ["court b"]


def test_retirer_la_selection(panneau):
    for cle in "abc":
        panneau.ajouter(_courbe(cle))
    panneau.liste.item(1).setSelected(True)
    panneau.supprimer_selection()
    assert [c["cle"] for c in panneau.courbes] == ["a", "c"]


def test_plusieurs_graphes(panneau):
    panneau.ajouter(_courbe("a"))
    panneau.onglets.setCurrentIndex(1)                            # l'onglet « + »
    assert len(panneau.graphes) == 2 and panneau.actif == 1 and panneau.courbes == []
    panneau.ajouter(_courbe("b"))
    assert panneau.onglets.count() == 3                           # 2 graphes + « + »
    panneau.onglets.setCurrentIndex(0)
    assert [c["cle"] for c in panneau.courbes] == ["a"] and panneau.liste.count() == 1
    panneau.fermer_graphe(0)
    assert len(panneau.graphes) == 1 and [c["cle"] for c in panneau.courbes] == ["b"]


def test_dernier_graphe_jamais_ferme(panneau):
    """Cas limite : fermer le seul graphe, ou l'onglet « + », ne fait rien."""
    panneau.ajouter(_courbe("a"))
    panneau.fermer_graphe(0)
    panneau.fermer_graphe(1)
    assert len(panneau.graphes) == 1 and len(panneau.courbes) == 1


def test_panneau_vide_signale(panneau):
    vus = []
    panneau.vide.connect(lambda: vus.append(True))
    panneau.ajouter(_courbe("a"))
    panneau.vider()
    assert vus


def test_courbe_impossible_dit_pourquoi(onglet, sans_dialogue):
    _choisir_champ(onglet, "point:Velocity")
    onglet.vue.poser_sonde("Plate_1", element=1)               # pas de nœud pour un champ aux nœuds
    assert onglet.tracer_courbe_sonde() is None
    assert sans_dialogue and onglet.graphe.courbes == []


def test_export_csv_des_courbes(onglet, destination, tmp_path):
    pytest.importorskip("h5py")
    pytest.importorskip("matplotlib")
    _sonde_sur_la_plaque(onglet)
    onglet.tracer_courbe_sonde()
    destination["chemin"] = str(tmp_path / "sonde")
    ecrit = onglet.exporter_courbes_csv()
    assert ecrit == (tmp_path / "sonde.csv").resolve()
    texte = ecrit.read_bytes().decode("utf-8-sig")
    assert "Von Mises" in texte and ";" in texte              # nom affiché dans la liste
    assert onglet.exporter_courbes_csv() is None               # U11 : jamais d'écrasement


# --- VERSION 1.7 : nouvel agencement (U20), échelle de couleur (P18), vues (P19) ----------

def test_trois_onglets_de_reglages(onglet):
    titres = [onglet.onglets_reglages.tabText(i) for i in range(onglet.onglets_reglages.count())]
    assert titres == ["Affichage", "Sonde", "Export"]


def test_reglages_de_couleur_transmis(onglet, zones):
    rendus = zones[-1].rendus
    onglet.choix_palette.setCurrentIndex(onglet.choix_palette.findData("froid_chaud"))
    onglet.saisie_bandes.setValue(8)
    onglet.case_gris_hors_plage.setChecked(True)
    onglet.choix_notation.setCurrentIndex(onglet.choix_notation.findData("scientifique"))
    vue = onglet.vue
    assert (vue.palette, vue.bandes, vue.gris_hors_plage, vue.notation) == \
        ("froid_chaud", 8, True, "scientifique")
    assert not onglet.saisie_etiquettes.isEnabled()                # étiquettes aux limites des bandes
    assert zones[-1].rendus > rendus


def test_echelle_log_impossible_dit_pourquoi(onglet):
    onglet.vue.plage_figee = (-5.0, 5.0)
    onglet.case_log.setChecked(True)
    onglet.actualiser()
    assert "logarithmique" in onglet.message_couleurs.text()


def test_vues_selon_les_axes(onglet, zones):
    actions = onglet.bouton_vues.menu().actions()
    assert len(actions) == 7
    rendus = zones[-1].rendus
    actions[0].trigger()
    assert zones[-1].rendus == rendus + 1


def test_isoler_puis_tout_montrer(onglet):
    onglet.isoler_piece("Plate_1")
    visibles = {p.nom for p in onglet.vue.pieces if p.visible}
    assert visibles == {"Plate_1"}
    for element in onglet.lignes_pieces():
        attendu = Qt.Checked if element.text(0) == "Plate_1" else Qt.Unchecked
        assert element.checkState(0) == attendu
    onglet.isoler_piece(None)
    assert all(p.visible for p in onglet.vue.pieces)


def test_lecteur_premier_et_dernier_pas(onglet):
    onglet.aller_au_pas(onglet.dernier_pas())
    assert onglet.vue.pas == onglet.dernier_pas()
    onglet.aller_au_pas(0)
    assert onglet.vue.pas == 0


# --- VERSION 1.8 : établi commun (U23) -----------------------------------------------

def test_arbre_en_quatre_groupes(onglet):
    """U23 : Pièces, Sondes, Courbes, Coupes ; rien d'autre que les pièces à l'ouverture."""
    arbre = onglet.arbre
    titres = [arbre.topLevelItem(i).text(0) for i in range(arbre.topLevelItemCount())]
    assert titres == ["Pièces", "Sondes", "Courbes", "Coupes"]
    assert [arbre.groupe(c).text(1) for c in ("sondes", "courbes", "coupes")] == ["0", "0", "0"]


def test_pastille_couleur_de_la_piece(onglet):
    """P20 : sans champ, la pièce prend la couleur de sa pastille."""
    from vue3d import hub_vue3d
    onglet.choix_champ.setCurrentIndex(0)                       # couleur unie
    premiere = onglet.vue.pieces[0]
    assert premiere.acteur.GetProperty().GetColor() == pytest.approx(hub_vue3d.COULEURS_PIECES[0])
    assert not onglet.lignes_pieces()[0].icon(0).isNull()


def test_coupe_dans_l_arbre_et_clic_mene_au_reglage(onglet):
    onglet.choix_coupe.setCurrentIndex(1)
    lignes = onglet.arbre.lignes("coupes")
    assert len(lignes) == 1 and "%" in lignes[0].text(0)
    onglet.onglets_reglages.sections["coupe"].replier(True)
    onglet.onglets_reglages.setCurrentIndex(2)
    onglet._ligne_choisie(lignes[0])
    assert onglet.onglets_reglages.currentIndex() == 0
    assert not onglet.onglets_reglages.sections["coupe"].est_repliee()
    onglet.choix_coupe.setCurrentIndex(0)
    assert onglet.arbre.lignes("coupes") == []


def test_sonde_et_graphes_dans_l_arbre(onglet):
    onglet.vue.sonde = {"piece": "Plate_1", "element": 7, "noeud": 3}
    onglet._actualiser_arbre()
    sondes = onglet.arbre.lignes("sondes")
    assert len(sondes) == 1 and "7" in sondes[0].text(0) and "Plate_1" in sondes[0].text(0)
    onglet._ligne_choisie(sondes[0])
    assert onglet.onglets_reglages.tabText(onglet.onglets_reglages.currentIndex()) == "Sonde"
    onglet.graphe.ajouter({"x": [0, 1], "y": [1, 2], "libelle": "a", "cle": "a"})
    onglet.graphe.nouveau_graphe()
    courbes = onglet.arbre.lignes("courbes")
    assert [c.text(0) for c in courbes] == ["Graphe 1 · 1 courbe(s)", "Graphe 2 · 0 courbe(s)"]
    onglet._ligne_choisie(courbes[0])
    assert onglet.graphe.actif == 0


def test_temps_affiche_replie_d_office(onglet):
    """U23 : section rarement utile repliée ; ses réglages restent (ET3)."""
    sections = onglet.onglets_reglages.sections
    assert sections["temps"].est_repliee() and not sections["echelle"].est_repliee()
    assert onglet.saisie_echelle.text() == "1"


# --- VERSION 1.9 : passerelle vers la page Courbes (U24) ------------------------------

def test_page_courbes_enregistre_puis_signale(onglet, destination, tmp_path):
    pytest.importorskip("matplotlib")
    recus = []
    onglet.vers_courbes.connect(recus.append)
    assert not onglet.graphe.bouton_page_courbes.isEnabled()       # aucune courbe
    onglet.graphe.ajouter({"x": [0.0, 1.0], "y": [1.0, 2.0], "libelle": "a", "cle": "a"})
    assert onglet.graphe.bouton_page_courbes.isEnabled()
    destination["chemin"] = str(tmp_path / "vers_courbes")
    onglet.graphe.bouton_page_courbes.click()
    assert recus == [(tmp_path / "vers_courbes.csv").resolve()] and recus[0].is_file()


def test_page_courbes_annulee_ne_signale_rien(onglet, destination, tmp_path):
    """Cas limite : boîte annulée, ou fichier existant (U11) : rien n'est envoyé."""
    pytest.importorskip("matplotlib")
    recus = []
    onglet.vers_courbes.connect(recus.append)
    onglet.graphe.ajouter({"x": [0.0, 1.0], "y": [1.0, 2.0], "libelle": "a", "cle": "a"})
    destination["chemin"] = ""
    assert onglet.envoyer_vers_courbes() is None
    assert recus == []
