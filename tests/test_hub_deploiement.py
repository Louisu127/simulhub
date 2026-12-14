# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_deploiement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.1 (2026-12-14 : quatre images, 7.4)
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

__version__ = "1.1"

ICI = Path(__file__).resolve().parents[1]
COMPOSE = ICI / "serveur" / "docker" / "docker-compose.yml"
WORKFLOW = ICI / ".github" / "workflows" / "images.yml"
IMAGES = ("simulhub-serveur", "simulhub-prepomax", "simulhub-radedit", "simulhub-proxy")


def test_compose_designe_les_quatre_images_locales():
    """G3 : toute ligne « image: simulhub-… » est une des images construites.

    VERSION 1.1 (7.4) : quatre images ; simulhub-serveur sert aussi au service
    « preparation », d'où deux lignes pour elle.
    """
    texte = COMPOSE.read_text(encoding="utf-8")
    for nom in IMAGES:
        assert re.findall(rf"(?m)^\s+image: {nom}:\S+$", texte), nom
    locales = re.findall(r"(?m)^\s+image: (simulhub-[\w-]+):\S+$", texte)
    assert set(locales) == set(IMAGES)
    assert locales.count("simulhub-serveur") == 2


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


# --- VERSION 1.1 : une seule stack (SimulHub 7.4) -----------------------------------

def _services():
    return yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]


def test_tout_attend_la_preparation():
    """C6 : aucun service ne démarre avant que les dossiers soient prêts."""
    services = _services()
    assert services["preparation"]["command"] == ["/usr/local/bin/preparer_dossiers.sh"]
    for nom, service in services.items():
        if nom != "preparation":
            assert service["depends_on"]["preparation"]["condition"] == \
                "service_completed_successfully", nom


def test_mot_de_passe_obligatoire_et_rien_a_copier_en_ssh():
    """C5 : pas de valeur par défaut ; plus de Caddyfile ni motdepasse.caddy sur l'hôte."""
    proxy = _services()["proxy"]
    assert any(e.startswith("SIMULHUB_MOTDEPASSE=${SIMULHUB_MOTDEPASSE:?") for e in proxy["environment"])
    assert not any("Caddyfile" in v or "motdepasse" in v for v in proxy["volumes"])


def test_dossier_prepomax_ecrit_par_simulhub_lu_par_prepomax():
    """C8 : l'assistant écrit, PrePoMax ne fait que lire."""
    services = _services()
    assert "${DOSSIER:-/srv/simulhub}/prepomax_appli:/prepomax_appli" in services["simulhub"]["volumes"]
    assert "${DOSSIER:-/srv/simulhub}/prepomax_appli:/opt/prepomax:ro" in services["prepomax"]["volumes"]
