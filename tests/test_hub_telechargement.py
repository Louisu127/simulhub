# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_telechargement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-24)
================================================================================

Tests de coeur/hub_telechargement.py (TL1 à TL6), de installer_outil.py (IO1,
IO2) et de la case OpenCourant de l'installeur (IS4). Aucun accès réseau :
`lecteur` rend des réponses de GitHub fabriquées et un petit zip rangé comme
celui d'OpenCourant (dossier de tête « OpenCourant/ »).
================================================================================
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import installer_outil
from coeur import hub_telechargement as tl
from coeur.hub_core import charger_configuration
from coeur.hub_installation import ErreurInstallation
from coeur.hub_maj import ErreurMaj

__version__ = "1.0"

RACINE = Path(__file__).resolve().parents[1]
URL = "https://exemple.invalid/OpenCourant_win64.zip"
INI = """
[general]
dossier_outils = outils

[racines]

[telechargement:OpenRADIOSS]
depot = OpenCourant/OpenCourant
fichier = OpenCourant_win64.zip

[etape:starter]
libelle = Starter
motif = (?P<base>.+)_0000\\.rad
ordre = 10
outil_defaut = starter

[outil:starter]
libelle = Starter
commande = "{outils}/OpenRADIOSS/exec/starter_win64.exe" -i "{fichier}"

[outil:moteur]
libelle = Moteur
commande = "{outils}/OpenRADIOSS/exec/engine_win64.exe" -i "{fichier}"
"""


@pytest.fixture
def ini(tmp_path):
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(INI, encoding="utf-8")
    return chemin


@pytest.fixture
def config(ini):
    return charger_configuration(ini)


def _zip(noms=("OpenCourant/exec/starter_win64.exe", "OpenCourant/exec/engine_win64.exe",
               "OpenCourant/hm_cfg_files/config/x.cfg")) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as archive:
        for nom in noms:
            archive.writestr(nom, nom)
    return tampon.getvalue()


def _release(etiquette, date, contenu=b"", nom="OpenCourant_win64.zip", url=URL, **autres):
    joint = {"name": nom, "browser_download_url": url, "size": len(contenu),
             "digest": "sha256:" + hashlib.sha256(contenu).hexdigest()}
    return {"tag_name": etiquette, "published_at": date, "assets": [joint], **autres}


def _lecteur(releases, contenu=b""):
    """Faux réseau : la liste des releases, puis le zip. Note les adresses lues."""
    def lire(url):
        lire.lues.append(url)
        return io.BytesIO(json.dumps(releases).encode() if "api.github.com" in url else contenu)
    lire.lues = []
    return lire


def test_release_la_plus_recente_qui_porte_le_fichier():
    """TL2 : ni brouillon, ni préversion, ni release sans le fichier voulu."""
    releases = [
        _release("mumps-20261109", "2026-11-09T00:00:00Z", nom="mumps.zip"),
        _release("brouillon", "2026-12-01T00:00:00Z", draft=True),
        _release("essai", "2026-12-02T00:00:00Z", prerelease=True),
        _release("latest-20261006", "2026-10-06T00:00:00Z"),
        _release("latest-20261011", "2026-10-11T00:00:00Z", b"abc"),
    ]
    publie = tl.chercher_fichier("a/b", "OpenCourant_win64.zip", _lecteur(releases))
    assert (publie.version, publie.octets) == ("latest-20261011", 3)
    assert publie.sha256 == hashlib.sha256(b"abc").hexdigest()


@pytest.mark.parametrize("reponse", [[], {"message": "Not Found"}, [{"tag_name": "x"}]])
def test_aucune_release_utilisable(reponse):
    with pytest.raises(ErreurInstallation, match="Aucune release"):
        tl.chercher_fichier("a/b", "OpenCourant_win64.zip", _lecteur(reponse))


def test_installation_complete(config, tmp_path):
    """TL4, TL5 : outil en place, marqueur écrit, zip effacé."""
    contenu = _zip()
    etapes = []
    resultat = tl.telecharger_et_installer(
        "openradioss", config, etapes.append,
        lecteur=_lecteur([_release("latest-20261011", "2026-10-11T00:00:00Z", contenu)], contenu))
    dossier = tmp_path / "outils" / "OpenRADIOSS"
    assert resultat.installe and "latest-20261011" in resultat.message and len(etapes) == 3
    assert (dossier / "exec" / "starter_win64.exe").is_file()
    assert "latest-20261011" in (dossier / tl.FICHIER_MARQUEUR).read_text(encoding="utf-8")
    assert [d.name for d in (tmp_path / "outils").iterdir()] == ["OpenRADIOSS"]


def test_deja_installe_rien_n_est_telecharge(config, tmp_path):
    """TL1 : ni réseau, ni marqueur sur le solveur de l'utilisateur."""
    execs = tmp_path / "outils" / "OpenRADIOSS" / "exec"
    execs.mkdir(parents=True)
    for nom in ("starter_win64.exe", "engine_win64.exe"):
        (execs / nom).write_text("le mien")
    lecteur = _lecteur([])
    assert not tl.telecharger_et_installer("OpenRADIOSS", config, lecteur=lecteur).installe
    assert lecteur.lues == []
    assert not (execs.parent / tl.FICHIER_MARQUEUR).exists()


@pytest.mark.parametrize("annonce, recu, message", [
    (_zip(), _zip()[:-5], "incomplet"),                              # coupure réseau
    (b"x" * 40, b"y" * 40, "empreinte"),                             # même taille, autre contenu
    (_zip(("a/exec/starter_win64.exe",)), None, "ne contient pas"),  # moteur absent
])
def test_fichier_refuse_ne_laisse_rien(config, tmp_path, annonce, recu, message):
    """TL3, TL4."""
    lecteur = _lecteur([_release("v", "2026-10-11T00:00:00Z", annonce)],
                       annonce if recu is None else recu)
    with pytest.raises(ErreurInstallation, match=message):
        tl.telecharger_et_installer("OpenRADIOSS", config, lecteur=lecteur)
    assert list((tmp_path / "outils").iterdir()) == []


def test_disque_plein(config, tmp_path, monkeypatch):
    contenu = _zip()
    monkeypatch.setattr(tl.shutil, "disk_usage", lambda _c: type("U", (), {"free": 1})())
    with pytest.raises(ErreurInstallation, match="Place insuffisante"):
        tl.telecharger_et_installer("OpenRADIOSS", config, lecteur=_lecteur(
            [_release("v", "2026-10-11T00:00:00Z", contenu)], contenu))
    assert list((tmp_path / "outils").iterdir()) == []


def test_section_absente_et_reseau_coupe(config):
    with pytest.raises(ErreurInstallation, match="telechargement:Autre"):
        tl.telecharger_et_installer("Autre", config)

    def coupe(_url):
        raise OSError("pas de réseau")
    with pytest.raises(ErreurMaj, match="pas de réseau"):
        tl.telecharger_et_installer("OpenRADIOSS", config, lecteur=coupe)


# --- installer_outil.py --------------------------------------------------------

def test_script_code_et_compte_rendu(ini, tmp_path, capsys):
    """IO2 : échec = code 1, message dans le compte rendu (BOM pour Inno Setup)."""
    rendu = tmp_path / "rendu.txt"
    assert installer_outil.principal(["Autre", "--ini", str(ini), "--compte-rendu", str(rendu)]) == 1
    assert rendu.read_bytes().startswith(b"\xef\xbb\xbf")
    assert "Autre" in rendu.read_text(encoding="utf-8-sig") and "Autre" in capsys.readouterr().out


def test_script_sans_aucun_paquet_pip():
    """IO1 : les modules nécessaires se chargent sans site-packages (-S)."""
    code = "import sys; sys.path.insert(0, sys.argv[1]); import installer_outil, coeur.hub_telechargement"
    fini = subprocess.run([sys.executable, "-I", "-S", "-c", code, str(RACINE)],
                          capture_output=True, text=True, timeout=60)
    assert fini.returncode == 0, fini.stderr


# --- cohérence avec l'installeur ---------------------------------------------

def test_case_de_l_installeur():
    """IS4 : décochée par défaut, même section, même marqueur que le code."""
    iss = (RACINE / "installeur" / "SimulHub.iss").read_text(encoding="utf-8-sig")
    case = next(l for l in iss.splitlines() if l.startswith('Name: "opencourant"'))
    assert "unchecked" in case
    assert "WizardIsTaskSelected('opencourant')" in iss
    assert "installer_outil.py') + '\" OpenRADIOSS " in iss
    assert "\\" + tl.FICHIER_MARQUEUR in iss
