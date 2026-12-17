# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_installation.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-17 : réglages gardés au remplacement, IN2) ; 1.1 (2026-12-17 : dossiers vides recréés, IN7) ; 1.0 (2026-12-17)
================================================================================

Tests de coeur/hub_installation.py (IN1 à IN6) : installation d'un programme
externe depuis son zip, dans le dossier des outils. Les zips sont fabriqués
dans un dossier temporaire, avec les dispositions réelles rencontrées :
dossier de tête versionné (ParaView), dossier de tête simple (OpenRadioss),
aucun dossier de tête (PrePoMax).

Les chemins du .ini sont écrits avec « / » (I20, tests sous Linux et
Windows).
================================================================================
"""

from __future__ import annotations

import zipfile

import pytest

from coeur.hub_core import charger_configuration
from coeur.hub_installation import (
    ErreurInstallation,
    analyser_zip,
    installer_depuis_zip,
    outils_installables,
    prefixe_dans_le_zip,
)

__version__ = "1.2"

INI = """
[general]
dossier_outils = outils
dossiers_livres = RadEdit

[racines]

[etape:resultat]
libelle = Résultat
motif = (?P<base>.+)\\.vtk
ordre = 10
outil_defaut = paraview

[outil:paraview]
libelle = ParaView
commande = "{outils}/ParaView/bin/paraview.exe" "{fichier}"
conserver = settings.bin ; reglages/perso.ini ; jamais_cree.txt

[outil:starter]
libelle = Starter
commande = "{outils}/OpenRADIOSS/exec/starter_win64.exe" -i "{fichier}"

[outil:moteur]
libelle = Moteur
commande = "{outils}/OpenRADIOSS/exec/engine_win64.exe" -i "{fichier}"

[outil:radedit]
libelle = RadEdit
commande = "{outils}/RadEdit/python/pythonw.exe" "{outils}/RadEdit/rad_gui.py"

[outil:systeme]
libelle = Python
commande = "{python}" "{fichier}"
"""


@pytest.fixture
def config(tmp_path):
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(INI, encoding="utf-8")
    return charger_configuration(chemin)


def _par_dossier(config):
    return {i.dossier: i for i in outils_installables(config)}


def _zip(chemin, fichiers: dict[str, bytes]):
    with zipfile.ZipFile(chemin, "w") as archive:
        for nom, contenu in fichiers.items():
            archive.writestr(nom, contenu)
    return chemin


def test_outils_deduits_des_commandes(config):
    installables = _par_dossier(config)
    assert set(installables) == {"ParaView", "OpenRADIOSS"}       # IN3 : RadEdit exclu
    radioss = installables["OpenRADIOSS"]
    assert radioss.executables == ["exec/starter_win64.exe", "exec/engine_win64.exe"]
    assert radioss.libelles == ["Starter", "Moteur"]
    assert not radioss.installe


@pytest.mark.parametrize("noms, attendu", [
    (["ParaView-6.0.1-Windows/bin/paraview.exe", "ParaView-6.0.1-Windows/lib/a.dll"],
     "ParaView-6.0.1-Windows/"),
    (["bin/paraview.exe"], ""),
    (["Dossier\\bin\\paraview.exe"], "Dossier/"),            # zip écrit avec « \ »
    (["x/bin/paraview.exe", "x/y/bin/paraview.exe"], "x/"),  # le plus court
    (["X/BIN/ParaView.EXE"], "X/"),                          # casse ignorée
])
def test_prefixe_trouve(noms, attendu):
    assert prefixe_dans_le_zip(noms, ["bin/paraview.exe"]) == attendu


def test_tous_les_executables_doivent_etre_au_meme_endroit():
    # Cas limite : le moteur est dans un autre dossier que le starter.
    with pytest.raises(ErreurInstallation):
        prefixe_dans_le_zip(["a/exec/starter_win64.exe", "b/exec/engine_win64.exe"],
                            ["exec/starter_win64.exe", "exec/engine_win64.exe"])


def test_mauvaise_archive_refusee(config, tmp_path):
    zip_ = _zip(tmp_path / "autre.zip", {"notepad++.exe": b"x"})
    with pytest.raises(ErreurInstallation):
        analyser_zip(zip_, _par_dossier(config)["ParaView"], config)


def test_zip_slip_refuse_avant_toute_ecriture(config, tmp_path):
    zip_ = _zip(tmp_path / "piege.zip", {"P/bin/paraview.exe": b"x",
                                         "P/../../evade.txt": b"x"})
    with pytest.raises(ErreurInstallation):
        installer_depuis_zip(zip_, _par_dossier(config)["ParaView"], config)
    assert not (tmp_path / "evade.txt").exists()
    assert not (tmp_path / "outils").exists() or not any((tmp_path / "outils").iterdir())


def test_installation_neuve(config, tmp_path):
    zip_ = _zip(tmp_path / "OpenRadioss.zip", {
        "OpenRadioss/exec/starter_win64.exe": b"s",
        "OpenRadioss/exec/engine_win64.exe": b"e",
        "OpenRadioss/hm_cfg_files/config/a.cfg": b"c" * 3000,
    })
    radioss = _par_dossier(config)["OpenRADIOSS"]
    plan = analyser_zip(zip_, radioss, config)
    assert (plan.prefixe, plan.fichiers, plan.remplace) == ("OpenRadioss/", 3, False)
    avancement = []
    assert installer_depuis_zip(zip_, radioss, config,
                                sur_avancement=lambda f, t: avancement.append((f, t))) == []
    assert radioss.installe
    assert (radioss.chemin / "hm_cfg_files" / "config" / "a.cfg").read_bytes() == b"c" * 3000
    assert avancement[-1] == (3002, 3002)
    # Rien ne traîne à côté (IN1).
    assert sorted(p.name for p in radioss.chemin.parent.iterdir()) == ["OpenRADIOSS"]


def test_remplacement_sans_copie(config, tmp_path):
    paraview = _par_dossier(config)["ParaView"]
    (paraview.chemin / "bin").mkdir(parents=True)
    (paraview.chemin / "bin" / "paraview.exe").write_bytes(b"ancien")
    (paraview.chemin / "vieux_fichier.txt").write_text("x")
    zip_ = _zip(tmp_path / "pv.zip", {"PV-6/bin/paraview.exe": b"nouveau"})
    assert analyser_zip(zip_, paraview, config).remplace
    installer_depuis_zip(zip_, paraview, config)
    assert (paraview.chemin / "bin" / "paraview.exe").read_bytes() == b"nouveau"
    assert not (paraview.chemin / "vieux_fichier.txt").exists()     # IN2 : remplacé
    assert sorted(p.name for p in paraview.chemin.parent.iterdir()) == ["ParaView"]


def test_arret_laisse_l_ancien_dossier(config, tmp_path):
    paraview = _par_dossier(config)["ParaView"]
    (paraview.chemin / "bin").mkdir(parents=True)
    (paraview.chemin / "bin" / "paraview.exe").write_bytes(b"ancien")
    zip_ = _zip(tmp_path / "pv.zip", {"bin/paraview.exe": b"nouveau"})
    with pytest.raises(ErreurInstallation):
        installer_depuis_zip(zip_, paraview, config, doit_arreter=lambda: True)
    assert (paraview.chemin / "bin" / "paraview.exe").read_bytes() == b"ancien"
    assert sorted(p.name for p in paraview.chemin.parent.iterdir()) == ["ParaView"]


def test_dossier_livre_jamais_installable(config, tmp_path):
    from coeur.hub_installation import OutilInstallable
    faux = OutilInstallable(dossier="RadEdit", chemin=config.dossier_outils / "RadEdit",
                            executables=["rad_gui.py"])
    zip_ = _zip(tmp_path / "r.zip", {"rad_gui.py": b"x"})
    with pytest.raises(ErreurInstallation):
        analyser_zip(zip_, faux, config)


def test_zip_illisible(config, tmp_path):
    faux = tmp_path / "pas_un.zip"
    faux.write_bytes(b"ceci n'est pas un zip")
    with pytest.raises(ErreurInstallation):
        analyser_zip(faux, _par_dossier(config)["ParaView"], config)


# --- IN7 (1.1) : dossiers vides ------------------------------------------------

def test_dossier_vide_du_zip_recree(config, tmp_path):
    """Cas réel : PrePoMax livre un dossier de travail vide, sans lequel il
    refuse d'ouvrir une géométrie (« The work directory does not exist. »)."""
    paraview = _par_dossier(config)["ParaView"]
    zip_ = _zip(tmp_path / "pv.zip", {"PV-6/bin/paraview.exe": b"x",
                                      "PV-6/Temp/": b"",
                                      "PV-6/a/b/vide/": b""})
    installer_depuis_zip(zip_, paraview, config)
    assert (paraview.chemin / "Temp").is_dir()
    assert (paraview.chemin / "a" / "b" / "vide").is_dir()


def test_dossier_vide_qui_sort_refuse(config, tmp_path):
    """Cas limite : un dossier vide en « .. » fait refuser toute l'archive (IN4)."""
    paraview = _par_dossier(config)["ParaView"]
    zip_ = _zip(tmp_path / "pv.zip", {"PV-6/bin/paraview.exe": b"x",
                                      "PV-6/../../evade/": b""})
    with pytest.raises(ErreurInstallation):
        analyser_zip(zip_, paraview, config)
    assert not (tmp_path / "evade").exists()


# --- IN2 révisé (1.2) : réglages gardés -----------------------------------------

def test_reglages_declares_gardes_au_remplacement(config, tmp_path):
    """Cas réel : PrePoMax garde settings.bin dans son dossier ; une nouvelle
    version ne doit pas l'effacer. Le fichier de l'ancien dossier l'emporte
    sur celui du zip ; un fichier déclaré mais absent n'est pas une erreur."""
    paraview = _par_dossier(config)["ParaView"]
    assert paraview.conserver == ["settings.bin", "reglages/perso.ini", "jamais_cree.txt"]
    (paraview.chemin / "bin").mkdir(parents=True)
    (paraview.chemin / "bin" / "paraview.exe").write_bytes(b"ancien")
    (paraview.chemin / "settings.bin").write_bytes(b"mes reglages")
    (paraview.chemin / "reglages").mkdir()
    (paraview.chemin / "reglages" / "perso.ini").write_text("x=1")
    (paraview.chemin / "cache.tmp").write_text("jetable")
    zip_ = _zip(tmp_path / "pv.zip", {"PV-6/bin/paraview.exe": b"nouveau",
                                      "PV-6/settings.bin": b"reglages d'usine"})
    plan = analyser_zip(zip_, paraview, config)
    assert plan.conserves == ["settings.bin", "reglages/perso.ini"]
    installer_depuis_zip(zip_, paraview, config)
    assert (paraview.chemin / "bin" / "paraview.exe").read_bytes() == b"nouveau"
    assert (paraview.chemin / "settings.bin").read_bytes() == b"mes reglages"
    assert (paraview.chemin / "reglages" / "perso.ini").read_text() == "x=1"
    assert not (paraview.chemin / "cache.tmp").exists()             # le reste est effacé
    assert not (paraview.chemin / "jamais_cree.txt").exists()


def test_installation_neuve_sans_rien_a_garder(config, tmp_path):
    """Cas limite : pas d'ancien dossier, rien à garder, aucune erreur."""
    paraview = _par_dossier(config)["ParaView"]
    zip_ = _zip(tmp_path / "pv.zip", {"PV-6/bin/paraview.exe": b"x"})
    assert analyser_zip(zip_, paraview, config).conserves == []
    installer_depuis_zip(zip_, paraview, config)
    assert paraview.installe

