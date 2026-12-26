# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_deploiement.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.5 (2026-12-26 : version d'OpenCourant figée, K1) ; 1.4 (2026-12-25 : inp2rad.py corrigé gardé dans l'image, K4) ; 1.3 (2026-12-22 : une préversion ne redéploie pas le serveur) ; 1.2 (2026-12-16 : alignés sur workflow 1.3 et compose 2.1) ; 1.1 (2026-12-14 : quatre images, 7.4)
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

__version__ = "1.5"

ICI = Path(__file__).resolve().parents[1]
COMPOSE = ICI / "serveur" / "docker" / "docker-compose.yml"
WORKFLOW = ICI / ".github" / "workflows" / "images.yml"
DOCKERFILE_SERVEUR = ICI / "serveur" / "docker" / "simulhub" / "Dockerfile"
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
    """G2 : seule une étiquette de version (ou un lancement manuel) publie.

    Workflow 1.3 : « 7.4 » sans « v » publie aussi (la release 7.4 de Louis
    portait cette étiquette). Une branche, elle, ne publie jamais.
    """
    flux = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    declencheurs = flux.get("on") or flux.get(True)    # « on » lu comme booléen par YAML 1.1
    assert set(declencheurs) == {"push", "workflow_dispatch"}
    assert set(declencheurs["push"]) == {"tags"}
    # Workflow 1.4 : les étiquettes à tiret (préversions) sont exclues. GitHub
    # lit les motifs dans l'ordre : l'exclusion doit venir en dernier.
    motifs = declencheurs["push"]["tags"]
    assert sorted(motifs[:-1]) == ["[0-9]*", "v*"]
    assert motifs[-1] == "!*-*"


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
    """C8 révisé (compose 2.1) : l'assistant écrit ; PrePoMax écrit aussi.

    PrePoMax refuse de démarrer sans droit d'écriture sur son propre dossier
    (premier essai réel du 2026-12-14) : le montage n'est plus en :ro.
    """
    services = _services()
    assert "${DOSSIER:-/srv/simulhub}/prepomax_appli:/prepomax_appli" in services["simulhub"]["volumes"]
    assert "${DOSSIER:-/srv/simulhub}/prepomax_appli:/opt/prepomax" in services["prepomax"]["volumes"]


def test_image_garde_l_inp2rad_corrige_de_simulhub():
    """K4 : le convertisseur du dépôt est copié, et rien ne passe par-dessus.

    De la 7.4 à la 8.0, un « cp » reprenait celui d'OpenCourant : les
    correctifs C3D20 / C3D15 disparaissaient du serveur sans aucun message.
    """
    # Commentaires retirés : ils ont le droit de citer inp2rad.py.
    lignes = [ligne for ligne in DOCKERFILE_SERVEUR.read_text(encoding="utf-8").splitlines()
              if "inp2rad" in ligne and not ligne.lstrip().startswith("#")]
    assert lignes == ["COPY outils/inp2rad ./outils/inp2rad"]
    livre = (ICI / "outils" / "inp2rad" / "inp2rad.py").read_text(encoding="utf-8")
    assert "def simulhub_lignes_bric20(" in livre   # cas limite : dépôt lui-même sans correctif


# Étiquette datée ET empreinte : une étiquette seule peut être repoussée.
IMAGE_FIGEE = r"ghcr\.io/opencourant/opencourant:latest-\d{8}@sha256:[0-9a-f]{64}"


@pytest.mark.parametrize("reference, figee", [
    ("ghcr.io/opencourant/opencourant:latest-20261011@sha256:" + "a" * 64, True),
    ("ghcr.io/opencourant/opencourant:latest", False),
    ("ghcr.io/opencourant/opencourant:latest-20261011", False),   # cas limite : sans empreinte
])
def test_reconnaitre_une_image_figee(reference, figee):
    assert bool(re.fullmatch(IMAGE_FIGEE, reference)) is figee


def test_version_du_solveur_figee():
    """K1 : même version de SimulHub, même solveur ; écrite à un seul endroit."""
    texte = DOCKERFILE_SERVEUR.read_text(encoding="utf-8")
    references = re.findall(r"(?m)^ARG OPENCOURANT_IMAGE=(\S+)$", texte)
    assert len(references) == 1 and re.fullmatch(IMAGE_FIGEE, references[0]), references
    script = (DOCKERFILE_SERVEUR.parents[1] / "construire_images.sh").read_text(encoding="utf-8")
    commandes = [l for l in script.splitlines() if not l.lstrip().startswith("#")]
    assert not any("opencourant/opencourant" in l for l in commandes)
