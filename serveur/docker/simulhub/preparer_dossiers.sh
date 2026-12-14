#!/bin/bash
# =============================================================================
# SimulHub serveur — simulhub/preparer_dossiers.sh — version 1.0 (2026-12-14)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Commande du service « preparation » de la stack (SimulHub 7.4) : remplace
# installer_dossiers.sh, qu'il fallait lancer en SSH. Tourne en root, une
# fois à chaque déploiement, AVANT les autres services (depends_on :
# service_completed_successfully).
#
# Invariants :
#   C6. Ne crée que ce qui MANQUE, et ne change le propriétaire (PUID:PGID)
#       que de ce qu'il vient de créer : un dossier existant, ses fichiers et
#       les études ne sont jamais touchés (pas de chown -R).
#   C7. Toute erreur arrête le service avec un code non nul : la stack ne
#       démarre alors pas les autres services, et Portainer le montre.
# Racine : /srv/simulhub dans ce conteneur = ${DOSSIER} sur l'hôte.
# =============================================================================
set -euo pipefail
RACINE=/srv/simulhub
PUID="${PUID:-1000}"
PGID="${PGID:-1000}"
[ -d "$RACINE" ] || { echo "ERREUR : $RACINE absent (volume DOSSIER de la stack)." >&2; exit 1; }

creer() {   # creer <chemin relatif> <propriétaire>
    local chemin="$RACINE/$1"
    if [ ! -d "$chemin" ]; then
        mkdir -p "$chemin"
        chown "$2" "$chemin"
        echo "Créé : $chemin ($2)"
    fi
}
# Données partagées par les conteneurs qui tournent sous PUID:PGID (C3).
for d in etudes echange donnees prepomax_config prepomax_appli; do
    creer "$d" "$PUID:$PGID"
done
# Données de Caddy (le proxy tourne en root dans son conteneur).
creer proxy "0:0"
creer proxy/data "0:0"
creer proxy/config "0:0"
echo "Dossiers prêts sous $RACINE (DOSSIER de la stack)."
