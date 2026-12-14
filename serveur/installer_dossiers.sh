#!/bin/bash
# =============================================================================
# SimulHub serveur — installer_dossiers.sh — version 1.0 (2026-12-14)
# =============================================================================
# Prépare l'arborescence des données sous DOSSIER (défaut /srv/simulhub) et y
# copie le Caddyfile. À lancer UNE fois, en SSH, avec sudo si /srv
# appartient à root. Ne remplace jamais un fichier existant.
# Usage : sudo ./installer_dossiers.sh [/srv/simulhub] [utilisateur]
# =============================================================================
set -eu
ICI="$(cd "$(dirname "$0")" && pwd)"
DOSSIER="${1:-/srv/simulhub}"
PROPRIETAIRE="${2:-${SUDO_USER:-$(id -un)}}"
for d in etudes echange donnees prepomax_config prepomax_appli proxy/data proxy/config; do
    mkdir -p "$DOSSIER/$d"
done
if [ -e "$DOSSIER/proxy/Caddyfile" ]; then
    echo "Caddyfile déjà présent, conservé (comparer avec $ICI/proxy/Caddyfile)."
else
    cp "$ICI/proxy/Caddyfile" "$DOSSIER/proxy/Caddyfile"
fi
chown -R "$PROPRIETAIRE": "$DOSSIER"
echo "Arborescence prête sous $DOSSIER (propriétaire : $PROPRIETAIRE)."
echo "Étape suivante : ./outils/mot_de_passe.sh $DOSSIER"
