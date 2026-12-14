#!/bin/bash
# =============================================================================
# SimulHub serveur — lancer_veilleur.sh — version 1.0 (2026-12-14)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
# Lance le veilleur de la boîte aux lettres de PrePoMax (veilleur_outil.py),
# dans la session graphique (il doit pouvoir ouvrir des fenêtres Wine).
# Relancé s'il s'arrête : sans lui, toute demande de SimulHub resterait sans
# réponse (SimulHub l'afficherait comme « ne répond pas », X4).
# =============================================================================
export VEILLEUR_OUTIL=prepomax
export VEILLEUR_COMMANDE='/usr/local/bin/ouvrir_prepomax.sh "{fichier_wine}"'
export VEILLEUR_EXTENSIONS="${VEILLEUR_EXTENSIONS:-.pmx,.stp,.step,.igs,.iges,.brep,.stl,.inp,.unv}"
export VEILLEUR_ECHANGE=/echange
export VEILLEUR_ETUDES=/etudes
JOURNAL="$HOME/veilleur.log"
mkdir -p /echange/prepomax/demandes /echange/prepomax/reponses 2>/dev/null
while true; do
    python3 /opt/veilleur/veilleur_outil.py >>"$JOURNAL" 2>&1
    echo "$(date '+%F %T') veilleur arrêté (code $?), relance dans 5 s" >>"$JOURNAL"
    sleep 5
done
