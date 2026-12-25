# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_maj.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.2 (2026-12-25 : fichiers facultatifs, MJ7 et IS6) ; 1.1 (2026-12-17) — 1.1 : cohérence de l'installeur
================================================================================

Tests de coeur/hub_maj.py (MJ1 à MJ6) et de maj_simulhub.py (MS1 à MS3).
Aucun accès réseau : `lecteur` est remplacé par un faux qui rend des réponses
de GitHub figées. Les « installations » de SimulHub sont des dossiers
temporaires de quelques fichiers.
================================================================================
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from coeur import hub_maj
from coeur.hub_maj import (
    ErreurMaj,
    Installee,
    appliquer,
    est_protege,
    interroger,
    lire_installee,
    planifier,
    preparer,
    sauvegardes,
)

__version__ = "1.2"

MOTIFS = ["hub_config_local.ini", "_maj", "python", "WPy64-*", "exemples", "*.sauvegarde"]


class FausseReponse(io.BytesIO):
    def __init__(self, contenu: bytes, total: int | None = None):
        super().__init__(contenu)
        self.headers = {"Content-Length": str(total)} if total else {}


def lecteur_de(reponses: dict):
    def lecteur(url):
        if url not in reponses:
            raise OSError(f"injoignable : {url}")
        contenu = reponses[url]
        return FausseReponse(contenu if isinstance(contenu, bytes) else json.dumps(contenu).encode())
    return lecteur


def version_de_simulhub(dossier: Path, version: str, extra: dict | None = None) -> Path:
    """Arborescence minimale d'une version (FICHIERS_ESSENTIELS compris)."""
    fichiers = {"VERSION": f"{version}\n", "hub_config.ini": "[general]\n",
                "coeur/hub_core.py": f"# {version}\n", "bureau/hub_gui.py": "#\n",
                "maj_simulhub.py": "#\n", "requirements-bureau.txt": "PySide6\n"}
    fichiers.update(extra or {})
    for nom, texte in fichiers.items():
        chemin = dossier / nom
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(texte, encoding="utf-8")
    return dossier


def zip_github(chemin: Path, dossier: Path, tete: str = "simulhub-abc123") -> Path:
    with zipfile.ZipFile(chemin, "w") as archive:
        for fichier in sorted(dossier.rglob("*")):
            if fichier.is_file():
                archive.write(fichier, f"{tete}/{fichier.relative_to(dossier).as_posix()}")
    return chemin


# --- interroger (MJ5) --------------------------------------------------------

def test_release_plus_recente():
    lecteur = lecteur_de({hub_maj.API_GITHUB + "/repos/a/b/releases/latest":
                          {"tag_name": "v7.6", "body": "Notes", "published_at": "2026-12-20"}})
    dispo = interroger("a/b", "stable", Installee(version="7.5"), lecteur)
    assert dispo.plus_recente and dispo.version == "v7.6"
    assert dispo.url_zip.endswith("/a/b/zip/refs/tags/v7.6")
    assert not interroger("a/b", "stable", Installee(version="7.6"), lecteur).plus_recente


def test_canal_developpement_compare_le_commit():
    lecteur = lecteur_de({hub_maj.API_GITHUB + "/repos/a/b/commits/main":
                          {"sha": "f" * 40, "commit": {"message": "Titre\n\ncorps",
                                                       "committer": {"date": "2026-12-17T10:00:00Z"}}}})
    dispo = interroger("a/b", "developpement", Installee(commit="0" * 40), lecteur)
    assert dispo.plus_recente and dispo.notes == "Titre"
    assert not interroger("a/b", "developpement", Installee(commit="f" * 40), lecteur).plus_recente


def test_reseau_injoignable_message_lisible():
    with pytest.raises(ErreurMaj):
        interroger("a/b", "stable", Installee(), lecteur_de({}))


def test_sans_depot():
    with pytest.raises(ErreurMaj):
        interroger("", "stable", Installee(), lecteur_de({}))


# --- téléchargement et préparation (MJ4) -------------------------------------

def test_telecharger_et_preparer(tmp_path):
    source = version_de_simulhub(tmp_path / "v76", "7.6")
    octets = zip_github(tmp_path / "v.zip", source).read_bytes()
    racine = tmp_path / "SimulHub"
    avancement = []
    zip_ = hub_maj.telecharger("u", racine / "_maj" / "t.zip",
                               sur_avancement=lambda f, t: avancement.append(f),
                               lecteur=lecteur_de({"u": octets}))
    prepare = preparer(zip_, racine)
    assert (prepare / "VERSION").read_text().strip() == "7.6"       # tête retirée
    assert avancement[-1] == len(octets)


def test_version_incomplete_refusee(tmp_path):
    dossier = tmp_path / "x"
    (dossier).mkdir()
    (dossier / "VERSION").write_text("7.6")
    with pytest.raises(ErreurMaj):
        preparer(zip_github(tmp_path / "x.zip", dossier), tmp_path / "SimulHub")


# --- plan et application (MJ1 à MJ3) ------------------------------------------

def test_protection_par_dossier_et_motif():
    assert est_protege("WPy64-313130/python/python.exe", MOTIFS)
    assert est_protege("outils/RadEdit/x.ini.sauvegarde", MOTIFS)
    assert est_protege("Exemples/SIR-X/a.rad", MOTIFS)               # casse ignorée
    assert not est_protege("hub_config.ini", MOTIFS)


def test_application_protege_et_sauvegarde(tmp_path):
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5", {
        "hub_config_local.ini": "[racines]\nr1 = mes_etudes\n",
        "exemples/etude/a.rad": "à moi"})
    source = version_de_simulhub(tmp_path / "nouvelle", "7.6", {
        "hub_config_local.ini": "ÉCRASÉ ?", "exemples/etude/a.rad": "ÉCRASÉ ?",
        "coeur/nouveau.py": "#"})
    resultat = appliquer(source, racine, MOTIFS, Installee(canal="stable"))
    assert resultat.ok and resultat.version == "7.6"
    assert (racine / "hub_config_local.ini").read_text() == "[racines]\nr1 = mes_etudes\n"
    assert (racine / "exemples/etude/a.rad").read_text(encoding="utf-8") == "à moi"
    assert (racine / "coeur/nouveau.py").is_file()
    assert lire_installee(racine).version == "7.6"
    # MJ3 : l'ancienne version est sauvegardée.
    sauvegarde = sauvegardes(racine)[0]
    assert (sauvegarde / "coeur/hub_core.py").read_text() == "# 7.5\n"
    assert not resultat.dependances_changees


def test_premiere_maj_ne_supprime_rien_puis_manifeste(tmp_path):
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5", {"coeur/ancien.py": "#",
                                                                "mon_script.py": "#"})
    v76 = version_de_simulhub(tmp_path / "v76", "7.6", {"coeur/ancien.py": "#"})
    appliquer(v76, racine, MOTIFS, Installee())
    assert (racine / "mon_script.py").is_file()                      # MJ2 : pas de manifeste
    v77 = version_de_simulhub(tmp_path / "v77", "7.7")              # ancien.py retiré
    assert planifier(v77, racine, MOTIFS).a_supprimer == ["coeur/ancien.py"]
    appliquer(v77, racine, MOTIFS, Installee())
    assert not (racine / "coeur/ancien.py").exists()
    assert (racine / "mon_script.py").is_file()                      # jamais installé par nous


def test_facultatifs_absents_non_ajoutes(tmp_path):
    """MJ7 : un poste installé sans tests/ n'en reçoit pas ; une copie du
    dépôt garde les siens à jour. Un dossier vide compte comme absent."""
    from types import SimpleNamespace
    from coeur.hub_maj import motifs_proteges
    source = version_de_simulhub(tmp_path / "v81", "8.1", {
        "tests/test_a.py": "neuf", "Lancer_tests.bat": "neuf", "coeur/neuf.py": "#"})

    def motifs(racine):
        return motifs_proteges(SimpleNamespace(
            maj_proteges=MOTIFS, maj_facultatifs=["tests", "Lancer_tests.bat"], outils={},
            chemin_ini=racine / "hub_config.ini", dossiers_livres=[], dossier_outils=racine / "outils"))

    poste = version_de_simulhub(tmp_path / "poste", "8.0")
    (poste / "tests").mkdir()
    appliquer(source, poste, motifs(poste), Installee())
    assert (poste / "coeur/neuf.py").is_file()
    assert not (poste / "tests/test_a.py").exists() and not (poste / "Lancer_tests.bat").exists()

    depot = version_de_simulhub(tmp_path / "depot", "8.0", {"tests/test_a.py": "vieux",
                                                           "Lancer_tests.bat": "vieux"})
    appliquer(source, depot, motifs(depot), Installee())
    assert (depot / "tests/test_a.py").read_text() == "neuf"


def test_retour_arriere_par_la_sauvegarde(tmp_path):
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5")
    appliquer(version_de_simulhub(tmp_path / "v76", "7.6", {"coeur/neuf.py": "#"}),
              racine, MOTIFS, Installee(canal="developpement", commit="abc"))
    sauvegarde = sauvegardes(racine)[0]
    appliquer(sauvegarde, racine, MOTIFS, hub_maj.installee_de_sauvegarde(sauvegarde))
    assert (racine / "VERSION").read_text().strip() == "7.5"
    assert not (racine / "coeur/neuf.py").exists()
    assert not (racine / hub_maj.FICHIER_INSTALLEE).exists()        # resté dans la sauvegarde
    assert lire_installee(racine).version == "7.5"


def test_dependances_changees(tmp_path):
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5")
    source = version_de_simulhub(tmp_path / "v76", "7.6", {"requirements-bureau.txt": "PySide6\nscipy\n"})
    assert appliquer(source, racine, MOTIFS, Installee()).dependances_changees


def test_deux_sauvegardes_au_plus(tmp_path):
    import os
    import time
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.0")
    for numero in range(1, 5):
        appliquer(version_de_simulhub(tmp_path / f"v{numero}", f"7.{numero}"),
                  racine, MOTIFS, Installee())
        for indice, sauvegarde in enumerate(reversed(sauvegardes(racine))):
            os.utime(sauvegarde, (time.time() - 100 + indice, time.time() - 100 + indice))
    assert len(sauvegardes(racine)) == 2


def test_erreur_pendant_la_copie_remet_l_ancienne(tmp_path, monkeypatch):
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5")
    source = version_de_simulhub(tmp_path / "v76", "7.6", {"zzz/neuf.py": "#"})
    vrai_copier = hub_maj._copier

    def copier(a, b):
        if Path(str(b)).name == "neuf.py" and "_maj" not in str(b):
            raise OSError("disque plein")
        vrai_copier(a, b)
    monkeypatch.setattr(hub_maj, "_copier", copier)
    with pytest.raises(ErreurMaj):
        appliquer(source, racine, MOTIFS, Installee())
    assert (racine / "VERSION").read_text().strip() == "7.5"


# --- processus d'application (MS1 à MS3) -------------------------------------

def test_script_d_application_sans_relance(tmp_path):
    import maj_simulhub
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5")
    source = version_de_simulhub(tmp_path / "v76", "7.6")
    code = maj_simulhub.principal(["--cible", str(racine), "--source", str(source),
                                   "--canal", "developpement", "--commit", "abc",
                                   "--sans-relance"])
    assert code == 0
    resultat = hub_maj.lire_et_effacer_resultat(racine)
    assert resultat.ok and resultat.version == "7.6"
    assert lire_installee(racine).commit == "abc"
    assert hub_maj.lire_et_effacer_resultat(racine) is None          # lu une fois


def test_script_abandonne_si_simulhub_ne_se_ferme_pas(tmp_path, monkeypatch):
    import os
    import maj_simulhub
    monkeypatch.setattr(maj_simulhub, "DELAI_FERMETURE", 0.3)
    racine = version_de_simulhub(tmp_path / "SimulHub", "7.5")
    source = version_de_simulhub(tmp_path / "v76", "7.6")
    code = maj_simulhub.principal(["--cible", str(racine), "--source", str(source),
                                   "--pid", str(os.getpid()), "--sans-relance"])
    assert code == 1
    assert (racine / "VERSION").read_text().strip() == "7.5"          # MS1


# ---------------------------------------------------------------------------
# Installeur (installeur/SimulHub.iss, .github/workflows/installeur.yml)
# Ni Inno Setup ni Windows ici : on vérifie seulement la cohérence des
# fichiers entre eux, ce qu'une faute de frappe casserait sans bruit.
# ---------------------------------------------------------------------------

RACINE_DEPOT = Path(__file__).resolve().parent.parent


def test_installeur_coherent_avec_le_depot():
    iss = (RACINE_DEPOT / "installeur" / "SimulHub.iss").read_text(encoding="utf-8-sig")
    # Fichiers que le script désigne et qui doivent exister dans le dépôt.
    assert (RACINE_DEPOT / "SimulHub.ico").is_file()
    assert (RACINE_DEPOT / "requirements.txt").is_file()
    assert "requirements.txt" in iss
    assert (RACINE_DEPOT / "requirements-bureau.txt").is_file()
    assert (RACINE_DEPOT / "outils" / "RadEdit" / "Installer_dependances.bat").is_file()
    assert "-m bureau.hub_gui" in iss
    # Installation sans droits administrateur (SSD externe, poste verrouillé).
    assert "PrivilegesRequired=lowest" in iss
    # IS1 : exemples\ n'est jamais écrasé par une réinstallation.
    assert "onlyifdoesntexist" in iss
    # Le Python posé par l'installeur est bien protégé par la mise à jour.
    import configparser
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.read(RACINE_DEPOT / "hub_config.ini", encoding="utf-8")
    proteges = lecteur["mise_a_jour"]["proteges"]
    assert "python" in [m.strip() for m in proteges.replace(",", "\n").splitlines()]
    # IS6 et MJ7 : l'installeur et la mise à jour laissent de côté la même
    # liste, et chaque entrée existe (un renommage passerait inaperçu).
    exclus = {e.removesuffix("\\*").lstrip("\\").replace("\\", "/")
              for e in iss.split('Excludes: "')[1].split('"')[0].split(",")}
    facultatifs = {m.strip() for m in lecteur["mise_a_jour"]["facultatifs"].replace(",", "\n").splitlines() if m.strip()}
    assert facultatifs == exclus - {".git", ".github", "construction", "exemples", "__pycache__", "*.pyc"}
    assert all((RACINE_DEPOT / f).exists() for f in facultatifs)


def test_workflow_installeur_fige_python_et_verifie_version():
    yml = (RACINE_DEPOT / ".github" / "workflows" / "installeur.yml").read_text(encoding="utf-8")
    assert 'PYTHON_VERSION: "3.13.' in yml        # WI2 : version figée
    assert "Get-Content VERSION" in yml            # WI1 : comparaison au fichier VERSION
    assert "installeur\\SimulHub.iss" in yml
