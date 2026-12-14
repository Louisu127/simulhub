# =============================================================================
# SimulHub serveur — image « proxy » — serveur/docker/proxy/Dockerfile
# Version : 1.0 (2026-12-14) — SimulHub 7.4 (une seule stack)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Caddy officiel + le Caddyfile de SimulHub + un script de démarrage qui
# fabrique le fichier du mot de passe à partir des variables de la stack.
# Avant la 7.4, Caddyfile et motdepasse.caddy étaient copiés à la main sous
# /srv/simulhub/proxy (installer_dossiers.sh, mot_de_passe.sh) : il fallait
# une étape en SSH. Choix de Louis : tout passe par la stack Portainer.
#
# Invariants (en plus de C1–C3, voir le Caddyfile) :
#   C4. Le mot de passe n'est JAMAIS écrit sur le disque de l'hôte ni dans
#       l'image : seul son hachage bcrypt est écrit, dans le conteneur, au
#       démarrage (demarrer_proxy.sh). Changer de mot de passe = changer la
#       variable de la stack et la redéployer.
#   C5. Sans mot de passe défini, le proxy REFUSE de démarrer (message dans
#       le journal du conteneur) : jamais d'accès ouvert par oubli.
# Contexte de construction : la racine de SimulHub (comme les autres images).
# =============================================================================

FROM caddy:2

LABEL org.opencontainers.image.title="simulhub-proxy" \
      org.opencontainers.image.version="1.0"

COPY serveur/docker/proxy/Caddyfile /etc/caddy/Caddyfile
COPY serveur/docker/proxy/demarrer_proxy.sh /usr/local/bin/demarrer_proxy.sh
RUN chmod 755 /usr/local/bin/demarrer_proxy.sh

CMD ["/usr/local/bin/demarrer_proxy.sh"]
