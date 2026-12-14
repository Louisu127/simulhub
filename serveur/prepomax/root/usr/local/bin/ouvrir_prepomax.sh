#!/bin/bash
# =============================================================================
# SimulHub serveur — ouvrir_prepomax.sh — version 1.0 (2026-12-14)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
# Ouvre UN fichier dans une NOUVELLE instance de PrePoMax (X5) : jamais de
# réutilisation d'une fenêtre ouverte, donc aucun risque de perdre un travail
# non enregistré. Appelé par le veilleur avec le chemin Wine (E:\...).
# PrePoMax accepte un .pmx en argument (vérifié par Louis).
# =============================================================================
set -u
export WINEPREFIX="$HOME/.wine-prepomax"
export WINEARCH=win64
export WINEDEBUG=-all
EXE=$(find /opt/prepomax -maxdepth 3 -iname 'PrePoMax.exe' 2>/dev/null | head -n 1)
if [ -z "$EXE" ]; then
    echo "PrePoMax.exe introuvable dans /opt/prepomax" >&2
    exit 1
fi
cd "$(dirname "$EXE")" || exit 1
exec wine "$(basename "$EXE")" "$1" >>"$HOME/prepomax.log" 2>&1
