# =============================================================================
# SimulHub serveur — image « prepomax » — serveur/docker/prepomax/Dockerfile
# Version : 1.1 (2026-12-14) — reprise du kit de test 0.1, plus le veilleur ;
# 1.1 : hub_echange copié comme paquet coeur/ (veilleur 1.1) ;
# 1.2 : image 1.1, lancer_prepomax.sh 0.3 (version installée par l'assistant, B10)
# 1.3 (2026-12-16) : hub_langue copié avec hub_echange (messages traduisibles)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Rôle : image qui fait tourner PrePoMax (application Windows .NET 4.8) sous
# Wine, et l'affiche dans un onglet du navigateur grâce à Selkies
# (image de base linuxserver.io). Seule la fenêtre PrePoMax est visible :
# pas de bureau, pas de barre des tâches.
#
# Choix :
#   - Session X11 (openbox) plutôt que Wayland : Wine est plus éprouvé sous X11.
#   - PrePoMax n'est PAS copié dans l'image : il est monté dans /opt/prepomax.
#     On change de version en changeant de dossier, sans reconstruire.
#   - Le préfixe Wine (avec .NET 4.8) est créé au premier démarrage, dans
#     /config (volume persistant), pas pendant la construction : winetricks
#     a besoin d'un affichage, et le préfixe survit ainsi aux mises à jour
#     de l'image.
#   - winetricks est pris sur le dépôt officiel : le paquet Debian est dans
#     « contrib », souvent absent des images de base.
#
# Version 1.0 : ajout du VEILLEUR de la boîte aux lettres (hub_echange,
# X1–X5) : SimulHub dépose une demande dans /echange/prepomax/, le veilleur
# ouvre le fichier dans une NOUVELLE fenêtre PrePoMax (X5). Il est lancé par
# l'autostart, à côté de PrePoMax. Contexte de construction : le dossier
# SimulHub entier (construire_images.sh).
#
# Invariants :
#   B5. Le préfixe Wine vit dans /config/.wine-prepomax, jamais dans l'image.
#   B6. Le lecteur E: de Wine pointe sur /etudes, seul dossier d'échange
#       avec le reste de la plateforme.
# =============================================================================

FROM ghcr.io/linuxserver/baseimage-selkies:debiantrixie

LABEL org.opencontainers.image.title="simulhub-prepomax" \
      org.opencontainers.image.version="1.1"

# Titre affiché dans l'onglet du navigateur
ENV TITLE="PrePoMax"

# Wine 64 bits + 32 bits (les installeurs .NET en ont besoin),
# outils requis par winetricks (cabextract, winbind), terminal pour
# afficher la préparation du premier démarrage, polices de base.
RUN dpkg --add-architecture i386 \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
      wine wine64 wine32:i386 \
      cabextract winbind unzip curl ca-certificates \
      xterm fonts-liberation python3 \
 && curl -fsSL -o /usr/local/bin/winetricks \
      https://raw.githubusercontent.com/Winetricks/winetricks/master/src/winetricks \
 && chmod +x /usr/local/bin/winetricks \
 && rm -rf /var/lib/apt/lists/*

# autostart (openbox) + scripts de lancement
COPY serveur/docker/prepomax/root/ /
COPY outils/veilleur/veilleur_outil.py /opt/veilleur/
# Paquet coeur/ réduit à hub_echange et à hub_langue, dont il a besoin pour ses
# messages (aucune langue installée ici : ils restent en français) ;
# le veilleur importe « from coeur import hub_echange ».
COPY coeur/__init__.py coeur/hub_echange.py coeur/hub_langue.py /opt/veilleur/coeur/
RUN chmod +x /usr/local/bin/*.sh && chmod -R a+rX /opt/veilleur

EXPOSE 3000 3001
VOLUME /config
