#!/bin/bash
# =============================================================================
# SimulHub serveur — construire_images.sh — version 1.3 (2026-12-14) — 1.1 : image 7.3 ; 1.2 : rangé dans serveur/docker/ ; 1.3 : 7.4, quatre images (proxy)
# =============================================================================
# SECOURS (en service : GitHub Actions, MISE_A_JOUR.md). Construit les quatre images locales, à lancer en SSH sur le serveur depuis
# le dossier SimulHub décompressé (Portainer, en éditeur web, ne sait pas
# construire). Le contexte est le dossier SimulHub entier.
#   simulhub-serveur:7.4   appli web + OpenCourant (+ préparation des dossiers)
#   simulhub-prepomax:1.1  PrePoMax sous Wine + veilleur
#   simulhub-proxy:1.0     Caddy + Caddyfile + mot de passe par variable
#   simulhub-radedit:0.1   RadEdit web
# Option : OPENCOURANT_IMAGE=ghcr.io/opencourant/opencourant:latest-AAAAMMJJ
# pour figer une version d'OpenCourant (K1).
# =============================================================================
set -eu
RACINE="$(cd "$(dirname "$0")/../.." && pwd)"   # racine de SimulHub, deux niveaux au-dessus
cd "$RACINE"
OC="${OPENCOURANT_IMAGE:-ghcr.io/opencourant/opencourant:latest}"
echo "== simulhub (base $OC)"
docker build --build-arg OPENCOURANT_IMAGE="$OC" -f serveur/docker/simulhub/Dockerfile -t simulhub-serveur:7.4 .
echo "== prepomax"
docker build -f serveur/docker/prepomax/Dockerfile -t simulhub-prepomax:1.1 .
echo "== radedit"
docker build -f serveur/docker/radedit/Dockerfile -t simulhub-radedit:0.1 .
echo "== proxy"
docker build -f serveur/docker/proxy/Dockerfile -t simulhub-proxy:1.0 .
echo "Images prêtes :"
docker image ls | grep -E "^simulhub-(serveur|prepomax|radedit|proxy)"
