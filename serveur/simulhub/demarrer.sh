#!/bin/bash
# =============================================================================
# SimulHub serveur — demarrer.sh — version 1.0 (2026-12-14)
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
exec python /opt/simulhub/hub_web.py --server --host 0.0.0.0 --port 8080
