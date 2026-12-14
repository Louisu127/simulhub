#!/bin/sh
# =============================================================================
# SimulHub serveur — proxy/demarrer_proxy.sh — version 1.0 (2026-12-14)
# Point d'entrée du conteneur proxy (image Caddy, shell sh d'Alpine).
#   C4 : hache SIMULHUB_MOTDEPASSE (bcrypt, par Caddy) et écrit seulement le
#        hachage dans /etc/caddy/motdepasse.caddy, DANS le conteneur.
#        Une valeur qui commence déjà par « $2a$ », « $2b$ » ou « $2y$ » est
#        prise pour un hachage et utilisée telle quelle.
#   C5 : variable vide ou absente -> arrêt avec un message, pas de démarrage.
# Variables : SIMULHUB_UTILISATEUR (défaut « simulhub »), SIMULHUB_MOTDEPASSE.
# =============================================================================
set -eu
UTILISATEUR="${SIMULHUB_UTILISATEUR:-simulhub}"
MDP="${SIMULHUB_MOTDEPASSE:-}"
if [ -z "$MDP" ]; then
    echo "ERREUR : SIMULHUB_MOTDEPASSE est vide. Définissez-la dans les variables" >&2
    echo "de la stack (Portainer > Stacks > simulhub > Environment variables)." >&2
    exit 1
fi
case "$UTILISATEUR" in
    *[!A-Za-z0-9._-]*) echo "ERREUR : SIMULHUB_UTILISATEUR « $UTILISATEUR » : lettres, chiffres, . _ - seulement." >&2; exit 1 ;;
esac
case "$MDP" in
    '$2a$'*|'$2b$'*|'$2y$'*) HACHE="$MDP" ;;
    *) HACHE=$(caddy hash-password --plaintext "$MDP") ;;
esac
unset MDP SIMULHUB_MOTDEPASSE
umask 077
printf 'basic_auth {\n\t%s %s\n}\n' "$UTILISATEUR" "$HACHE" > /etc/caddy/motdepasse.caddy
echo "Mot de passe du proxy prêt pour l'utilisateur « $UTILISATEUR »."
exec caddy run --config /etc/caddy/Caddyfile --adapter caddyfile
