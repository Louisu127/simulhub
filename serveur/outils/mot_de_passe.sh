#!/bin/bash
# =============================================================================
# SimulHub serveur — outils/mot_de_passe.sh — version 1.0 (2026-12-14)
# =============================================================================
# Crée (ou remplace) le fichier du mot de passe du proxy :
#   <DOSSIER>/proxy/motdepasse.caddy
# Le mot de passe est demandé au clavier, haché par Caddy (bcrypt) ; seul le
# hachage est écrit. Usage : ./mot_de_passe.sh [/srv/simulhub] [utilisateur]
# Après changement : redémarrer le conteneur simulhub-proxy.
# =============================================================================
set -eu
DOSSIER="${1:-/srv/simulhub}"
UTILISATEUR="${2:-louis}"
mkdir -p "$DOSSIER/proxy"
read -r -s -p "Mot de passe pour $UTILISATEUR : " MDP; echo
read -r -s -p "Encore une fois : " MDP2; echo
if [ "$MDP" != "$MDP2" ] || [ -z "$MDP" ]; then
    echo "Les deux saisies diffèrent (ou sont vides) : rien n'est changé." >&2
    exit 1
fi
HACHE=$(docker run --rm caddy:2 caddy hash-password --plaintext "$MDP")
cat > "$DOSSIER/proxy/motdepasse.caddy" <<FIN
# Créé par mot_de_passe.sh le $(date '+%F %T'). Hachage bcrypt seulement.
basic_auth {
	$UTILISATEUR $HACHE
}
FIN
chmod 600 "$DOSSIER/proxy/motdepasse.caddy"
echo "Écrit : $DOSSIER/proxy/motdepasse.caddy"
