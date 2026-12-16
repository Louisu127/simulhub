# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — tests/test_hub_service_prepomax.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-16 : tests à lien symbolique sautés sans le privilège
          Windows) ; 1.0 (2026-12-14)
================================================================================

Tests de l'installation de PrePoMax depuis un zip (PX1–PX6), sur des zips
fabriqués ici (le vrai PrePoMax pèse plusieurs centaines de Mo).

La bascule de version (PX4) crée un lien symbolique « courant ». Ce module
ne tourne que dans le conteneur Linux ; sous Windows sans privilège de
création de liens, les tests qui installent sont sautés (fixture
liens_symboliques de conftest.py).
================================================================================
"""

from __future__ import annotations

import os
import stat
import threading
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from serveur.appli import hub_service_prepomax as px

__version__ = "1.1"


def _zip(chemin: Path, entrees: dict[str, bytes], liens: dict[str, str] | None = None) -> Path:
    with zipfile.ZipFile(chemin, "w") as z:
        for nom, contenu in entrees.items():
            z.writestr(nom, contenu)
        for nom, cible in (liens or {}).items():
            info = zipfile.ZipInfo(nom)
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(info, cible)
    return chemin


def _prepomax(tmp_path: Path, racine: str = "PrePoMax v2.4.0/", nom="PrePoMax v2.4.0.zip") -> Path:
    return _zip(tmp_path / nom, {
        f"{racine}PrePoMax.exe": b"MZ" + b"0" * 100,
        f"{racine}Lib/gmsh.exe": b"MZ",
        f"{racine}Settings/defaut.txt": b"x",
    })


@pytest.fixture
def dossier(tmp_path):
    d = tmp_path / "prepomax_appli"
    d.mkdir()
    return d


# --- PX1 : contrôle du zip -----------------------------------------------------

def test_examen_retire_le_dossier_racine(tmp_path):
    examen = px.examiner(_prepomax(tmp_path))
    assert examen.prefixe == "PrePoMax v2.4.0"
    assert examen.exe == "PrePoMax.exe"
    assert examen.fichiers == 3


def test_examen_sans_dossier_racine(tmp_path):
    examen = px.examiner(_prepomax(tmp_path, racine=""))
    assert examen.prefixe == "" and examen.exe == "PrePoMax.exe"


@pytest.mark.parametrize("entrees, motif", [
    ({"lisezmoi.txt": b"x"}, "Aucun PrePoMax.exe"),
    ({"a/PrePoMax.exe": b"x", "b/PrePoMax.exe": b"x"}, "Plusieurs"),
    ({"../PrePoMax.exe": b"x"}, "remonte"),
    ({"/abs/PrePoMax.exe": b"x"}, "absolu"),
    ({"C:/PrePoMax.exe": b"x"}, "absolu"),
    ({"a/b/c/d/PrePoMax.exe": b"x", "x.txt": b""}, "trop profond"),
])
def test_zips_refuses(tmp_path, entrees, motif):
    with pytest.raises(px.ErreurPrepomax, match=motif):
        px.examiner(_zip(tmp_path / "z.zip", entrees))


def test_lien_symbolique_refuse(tmp_path):
    chemin = _zip(tmp_path / "z.zip", {"PrePoMax.exe": b"x"}, liens={"vers_etc": "/etc"})
    with pytest.raises(px.ErreurPrepomax, match="Lien symbolique"):
        px.examiner(chemin)


def test_pas_un_zip(tmp_path):
    faux = tmp_path / "faux.zip"
    faux.write_bytes(b"ceci n'est pas un zip")
    with pytest.raises(px.ErreurPrepomax, match="pas un zip"):
        px.examiner(faux)


def test_plafond_annonce(tmp_path):
    with pytest.raises(px.ErreurPrepomax, match="plafond"):
        px.examiner(_prepomax(tmp_path), plafond=50)


def test_zip_refuse_ne_laisse_aucune_trace(tmp_path, dossier):
    with pytest.raises(px.ErreurPrepomax):
        px.installer(_zip(tmp_path / "z.zip", {"x.txt": b""}), dossier)
    assert list(dossier.iterdir()) == []


# --- PX2, PX4 : installation et bascule -------------------------------------------

@pytest.mark.usefixtures("liens_symboliques")
def test_installation_complete(tmp_path, dossier):
    nom = px.installer(_prepomax(tmp_path), dossier, "PrePoMax v2.4.0.zip")
    assert nom.startswith("PrePoMax_v2.4.0_")
    assert (dossier / "versions" / nom / "PrePoMax.exe").is_file()
    assert (dossier / "versions" / nom / "Lib" / "gmsh.exe").is_file()
    lien = dossier / "courant"
    assert lien.is_symlink() and os.readlink(lien) == f"versions/{nom}"   # relatif
    assert (lien / "PrePoMax.exe").is_file()
    e = px.etat(dossier)
    assert e.courante == nom and e.exe == "PrePoMax.exe" and e.versions == [nom]
    assert not list((dossier / "versions").glob(".partiel_*"))


@pytest.mark.usefixtures("liens_symboliques")
def test_erreur_d_extraction_garde_la_version_en_service(tmp_path, dossier, monkeypatch):
    premiere = px.installer(_prepomax(tmp_path), dossier, "v1.zip")

    def panne(*_):
        raise OSError("disque plein")
    monkeypatch.setattr(px, "_extraire", panne)
    with pytest.raises(px.ErreurPrepomax, match="disque plein"):
        px.installer(_prepomax(tmp_path, nom="v2.zip"), dossier, "v2.zip")
    assert px.etat(dossier).courante == premiere
    assert not list((dossier / "versions").glob(".partiel_*"))


# --- PX3 : plafond sur les octets réels ---------------------------------------------

def test_plafond_sur_octets_reels(tmp_path, dossier, monkeypatch):
    chemin = _prepomax(tmp_path)
    vrai = px.examiner(chemin)
    # Un zip qui « ment » : l'examen annonce peu, l'extraction écrit plus.
    monkeypatch.setattr(px, "examiner", lambda *a, **k: vrai)
    with pytest.raises(px.ErreurPrepomax, match="contenu réel"):
        px.installer(chemin, dossier, plafond=50)
    assert not (dossier / "courant").exists()


# --- PX5 : versions gardées -------------------------------------------------------

@pytest.mark.usefixtures("liens_symboliques")
def test_versions_au_dela_de_garder_supprimees(tmp_path, dossier, monkeypatch):
    heures = iter(range(10, 20))

    def nom(nom_zip, maintenant=None):
        return f"PP_{datetime(2026, 12, 14, next(heures)):%Y%m%d_%H%M%S}"
    monkeypatch.setattr(px, "nom_de_version", nom)
    noms = [px.installer(_prepomax(tmp_path), dossier, garder=2) for _ in range(3)]
    assert px.lister_versions(dossier) == [noms[2], noms[1]]


@pytest.mark.usefixtures("liens_symboliques")
def test_la_version_courante_n_est_jamais_supprimee(tmp_path, dossier, monkeypatch):
    heures = iter(range(10, 20))
    monkeypatch.setattr(px, "nom_de_version",
                        lambda n, m=None: f"PP_{datetime(2026, 12, 14, next(heures)):%Y%m%d_%H%M%S}")
    vieux = px.installer(_prepomax(tmp_path), dossier, garder=1)
    px.installer(_prepomax(tmp_path), dossier, garder=5)
    px.utiliser(dossier, vieux)                      # retour en arrière
    px.installer(_prepomax(tmp_path), dossier, garder=1)
    # La plus récente est en service ; « vieux » n'est plus courant, donc
    # supprimable ; aucune erreur ni lien cassé.
    assert (dossier / "courant" / "PrePoMax.exe").is_file()


def test_utiliser_une_version_inconnue(dossier):
    with pytest.raises(px.ErreurPrepomax, match="inconnue"):
        px.utiliser(dossier, "rien")


# --- PX6 : une installation à la fois ---------------------------------------------

def test_une_seule_installation_a_la_fois(tmp_path, dossier):
    px._verrou.acquire()
    try:
        with pytest.raises(px.ErreurPrepomax, match="déjà en cours"):
            px.installer(_prepomax(tmp_path), dossier)
    finally:
        px._verrou.release()
    assert isinstance(px._verrou, type(threading.Lock()))


# --- état ---------------------------------------------------------------------------

def test_etat_d_une_copie_manuelle(dossier):
    (dossier / "PrePoMax v2.3").mkdir()
    (dossier / "PrePoMax v2.3" / "PrePoMax.exe").write_bytes(b"MZ")
    e = px.etat(dossier)
    assert e.copie_manuelle and e.exe == "PrePoMax v2.3/PrePoMax.exe" and e.courante is None


def test_etat_dossier_vide_ou_absent(tmp_path, dossier):
    assert px.etat(dossier) == px.EtatPrepomax()
    assert px.etat(tmp_path / "absent") == px.EtatPrepomax()


def test_dossier_absent_signale(tmp_path):
    with pytest.raises(px.ErreurPrepomax, match="introuvable"):
        px.installer(_prepomax(tmp_path), tmp_path / "absent")


def test_nom_de_version_nettoye():
    n = px.nom_de_version("C:\\Users\\x\\PrePoMax v2.4.0 (1).zip", datetime(2026, 12, 14, 18, 5, 1))
    assert n == "PrePoMax_v2.4.0_1_20261214_180501"


# --- PX7 : réception --------------------------------------------------------------

@pytest.mark.usefixtures("liens_symboliques")
def test_reception_puis_installation(tmp_path, dossier):
    contenu = _prepomax(tmp_path).read_bytes()
    with px.Reception(dossier, plafond=10 ** 6) as reception:
        for i in range(0, len(contenu), 100):
            reception.ecrire(contenu[i:i + 100])
        reception.fermer()
        nom = px.installer(reception.chemin, dossier, "PrePoMax v2.4.0.zip")
    assert px.etat(dossier).courante == nom
    assert not list(dossier.glob(".televersement_*"))       # supprimé à la sortie


def test_reception_plafonnee_et_nettoyee(dossier):
    with pytest.raises(px.ErreurPrepomax, match="taille maximale"):
        with px.Reception(dossier, plafond=10) as reception:
            reception.ecrire(b"x" * 11)
    assert list(dossier.iterdir()) == []


def test_reception_dossier_absent(tmp_path):
    with pytest.raises(px.ErreurPrepomax, match="introuvable"):
        with px.Reception(tmp_path / "absent", plafond=10):
            pass
