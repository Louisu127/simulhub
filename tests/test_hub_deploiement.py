# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_deploiement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-14)
================================================================================
Garde-fous de la mise à jour automatique du serveur (workflow
.github/workflows/images.yml, invariants G1–G3) : le compose du serveur et le
workflow doivent rester d'accord, sinon une version publiée partirait avec de
mauvaises images, ou pas du tout.
================================================================================
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

__version__ = "1.0"

ICI = Path(__file__).resolve().parents[1]
COMPOSE = ICI / "serveur" / "docker" / "docker-compose.yml"
WORKFLOW = ICI / ".github" / "workflows" / "images.yml"
IMAGES = ("simulhub-serveur", "simulhub-prepomax", "simulhub-radedit")


def test_compose_designe_les_trois_images_locales():
    """G3 : le workflow remplace exactement ces trois lignes « image: »."""
    texte = COMPOSE.read_text(encoding="utf-8")
    for nom in IMAGES:
        assert len(re.findall(rf"(?m)^\s+image: {nom}:\S+$", texte)) == 1, nom


def test_workflow_construit_et_remplace_les_memes_images():
    flux = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    construites = {e["nom"] for e in flux["jobs"]["images"]["strategy"]["matrix"]["include"]}
    assert construites == set(IMAGES)
    for entree in flux["jobs"]["images"]["strategy"]["matrix"]["include"]:
        assert (ICI / entree["dockerfile"]).is_file(), entree["dockerfile"]
    texte = WORKFLOW.read_text(encoding="utf-8")
    for nom in IMAGES:
        assert f"s#image: {nom}:[^ ]+#image: ghcr.io/$P/{nom}:$V#" in texte, nom


def test_le_deploiement_attend_les_images():
    """G1 : la branche « deploiement » n'est écrite qu'après les images."""
    flux = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert flux["jobs"]["deploiement"]["needs"] == "images"
    assert flux["jobs"]["images"]["strategy"]["fail-fast"] is True


def test_un_push_sur_main_ne_deploie_rien():
    """G2 : seule une étiquette v* (ou un lancement manuel) publie."""
    flux = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    declencheurs = flux.get("on") or flux.get(True)    # « on » lu comme booléen par YAML 1.1
    assert set(declencheurs) == {"push", "workflow_dispatch"}
    assert declencheurs["push"] == {"tags": ["v*"]}


def test_donnees_personnelles_hors_du_depot():
    ignores = (ICI / ".gitignore").read_text(encoding="utf-8").split()
    for nom in ("hub_preferences.json", "outils/RadEdit/rad_materiaux.json",
                "outils/RadEdit/rad_favoris.json"):
        assert nom in ignores, nom
