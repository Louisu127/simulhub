#!/bin/bash
# =============================================================================
# SimulHub serveur — kit de test — lancer_prepomax.sh
# Version : 0.3 (2026-12-14) — 0.3 : version installée par l'assistant (lien « courant »)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Rôle : point d'entrée de la session graphique du conteneur prepomax.
#   1. Prépare le préfixe Wine si besoin (preparer_prefixe.sh, dans un xterm).
#   2. Relie le lecteur E: de Wine au dossier /etudes (B6).
#   3. Lance PrePoMax, et le relance quand l'utilisateur le ferme, pour que
#      l'onglet du navigateur ne reste jamais vide.
#
# Invariants :
#   B6. Le lecteur E: pointe sur /etudes.
#   B8. Pas de relance en boucle sur un plantage : trois sorties en moins de
#       15 secondes d'affilée arrêtent la relance et affichent un message
#       (une défaillance doit être visible, jamais silencieuse).
#   B10. (0.3) PrePoMax.exe est cherché sous /opt/prepomax/courant, le lien
#       posé par l'assistant de SimulHub (Réglages > Installer une version
#       de PrePoMax, hub_service_prepomax). Sans ce lien (copie faite à la
#       main), recherche dans tout /opt/prepomax SAUF versions/. L'exécutable
#       est recherché à CHAQUE relance : une version installée pendant que
#       PrePoMax est ouvert sert dès sa prochaine ouverture.
# =============================================================================
set -u

export WINEPREFIX="$HOME/.wine-prepomax"
export WINEARCH=win64
export WINEDEBUG=-all          # journaux Wine coupés : très verbeux

DOSSIER_APPLI=/opt/prepomax
JOURNAL="$HOME/prepomax.log"

message() {
    # Affiche un message bloquant dans une fenêtre (seul moyen de prévenir
    # l'utilisateur, qui ne voit que l'onglet du navigateur).
    xterm -T "PrePoMax — problème" -e bash -c "echo \"$1\"; echo; read -p 'Entrée pour fermer'"
}

# --- 1. Préfixe Wine ---------------------------------------------------------
if [ ! -f "$WINEPREFIX/.prefixe_pret" ]; then
    xterm -T "Préparation de Wine pour PrePoMax" -geometry 110x35 \
          -e bash -c "/usr/local/bin/preparer_prefixe.sh; read -p 'Entrée pour continuer'"
    if [ ! -f "$WINEPREFIX/.prefixe_pret" ]; then
        message "La préparation de Wine a échoué. Journal : $HOME/preparation_wine.log"
        exit 1
    fi
fi

# --- 2. Lecteur E: -> /etudes ------------------------------------------------
# Wine ne relit la liste des lecteurs qu'au démarrage de wineserver : on
# arrête celui qui reste éventuellement de la préparation du préfixe AVANT
# de créer le lien, sinon E: n'apparaît pas dans les boîtes de dialogue
# (constaté au premier test, v0.1).
wineserver -k 2>/dev/null
wineserver -w 2>/dev/null
ln -sfn /etudes "$WINEPREFIX/dosdevices/e:"

# --- 3. Recherche de PrePoMax.exe (B10) -------------------------------------
trouver_exe() {
    if [ -L "$DOSSIER_APPLI/courant" ]; then
        find -L "$DOSSIER_APPLI/courant" -maxdepth 3 -iname 'PrePoMax.exe' 2>/dev/null | sort | head -n 1
    else
        find "$DOSSIER_APPLI" -maxdepth 3 -path "$DOSSIER_APPLI/versions" -prune -o \
             -iname 'PrePoMax.exe' -print 2>/dev/null | sort | head -n 1
    fi
}

# --- 4. Lancement avec relance (B8) ------------------------------------------
echecs_rapides=0
while true; do
    EXE=$(trouver_exe)
    if [ -z "$EXE" ]; then
        message "PrePoMax n'est pas installé. Dans SimulHub : Réglages > Installer une version de PrePoMax (zip Windows officiel). Puis appuyez sur Entrée."
        sleep 2
        continue
    fi
    debut=$(date +%s)
    # PrePoMax cherche ses sous-programmes (gmsh, netgen, ccx) à côté de lui.
    ( cd "$(dirname "$EXE")" && wine "$(basename "$EXE")" ) >>"$JOURNAL" 2>&1
    code=$?
    duree=$(( $(date +%s) - debut ))
    echo "$(date '+%F %T') PrePoMax terminé, code $code, après ${duree} s" >>"$JOURNAL"

    if [ "$duree" -lt 15 ]; then
        echecs_rapides=$((echecs_rapides + 1))
    else
        echecs_rapides=0
    fi
    if [ "$echecs_rapides" -ge 3 ]; then
        message "PrePoMax s'est fermé trois fois de suite au démarrage. Journal : $JOURNAL"
        exit 1
    fi
    sleep 2
done
