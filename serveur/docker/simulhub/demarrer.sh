#!/bin/bash
# =============================================================================
# SimulHub serveur — demarrer.sh — version 1.1 (2026-12-14) — 1.1 : lancé comme module du paquet serveur.appli
# Point d'entrée du conteneur simulhub.
#   K3 : le hub_config_serveur.ini en service est dans /donnees ; il n'est
#        copié depuis l'image que s'il est absent. S'il diffère du livré,
#        l'appli l'affiche dans un bandeau (jamais d'écrasement).
# =============================================================================
set -eu
mkdir -p /donnees
if [ ! -f "$SIMULHUB_INI" ]; then
    cp /opt/simulhub/hub_config_serveur.ini "$SIMULHUB_INI"
    echo "hub_config_serveur.ini créé dans $(dirname "$SIMULHUB_INI")"
fi
# -m depuis /opt/simulhub : la racine des paquets coeur/ et serveur/ entre
# dans le chemin de Python (imports « from coeur import … »).
cd /opt/simulhub
exec python -m serveur.appli.hub_web --server --host 0.0.0.0 --port 8080
