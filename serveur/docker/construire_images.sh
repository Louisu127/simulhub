#!/bin/bash
# =============================================================================
# SimulHub serveur — construire_images.sh — version 1.2 (2026-12-14) — 1.1 : image simulhub-serveur 7.3 (page Courbes) ; 1.2 : rangé dans serveur/docker/
# =============================================================================
# Construit les trois images locales, à lancer en SSH sur le serveur depuis
# le dossier SimulHub décompressé (Portainer, en éditeur web, ne sait pas
# construire). Le contexte est le dossier SimulHub entier.
#   simulhub-serveur:7.3   appli web + OpenCourant
#   simulhub-prepomax:1.0  PrePoMax sous Wine + veilleur
#   simulhub-radedit:0.1   RadEdit web
# Option : OPENCOURANT_IMAGE=ghcr.io/opencourant/opencourant:latest-AAAAMMJJ
# pour figer une version d'OpenCourant (K1).
# =============================================================================
set -eu
RACINE="$(cd "$(dirname "$0")/../.." && pwd)"   # racine de SimulHub, deux niveaux au-dessus
cd "$RACINE"
OC="${OPENCOURANT_IMAGE:-ghcr.io/opencourant/opencourant:latest}"
echo "== simulhub (base $OC)"
docker build --build-arg OPENCOURANT_IMAGE="$OC" -f serveur/docker/simulhub/Dockerfile -t simulhub-serveur:7.3 .
echo "== prepomax"
docker build -f serveur/docker/prepomax/Dockerfile -t simulhub-prepomax:1.0 .
echo "== radedit"
docker build -f serveur/docker/radedit/Dockerfile -t simulhub-radedit:0.1 .
echo "Images prêtes :"
docker image ls | grep -E "^simulhub-(serveur|prepomax|radedit)"
