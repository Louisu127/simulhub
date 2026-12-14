# =============================================================================
# SimulHub serveur — image « radedit » — serveur/docker/radedit/Dockerfile
# Version : 1.1 (2026-12-14) — 1.1 : déplacé dans serveur/docker/, contenu inchangé
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Rôle : RadEdit web (rad_web.py), appli séparée et autonome (D1 révisée).
# Seul le cœur Qt-free de RadEdit est utilisé ; PySide6 n'est pas installé.
# Contexte de construction : le dossier SimulHub entier.
# =============================================================================

FROM python:3.13-slim

LABEL org.opencontainers.image.title="simulhub-radedit" \
      org.opencontainers.image.version="0.1"

RUN pip install --no-cache-dir "trame>=4.0" "trame-vuetify>=3.3" "trame-code>=1.3"

WORKDIR /opt/radedit
COPY outils/RadEdit/rad_*.py outils/RadEdit/rad_config.ini ./
RUN chmod -R a+rX /opt/radedit

ENV RADEDIT_RACINE=/etudes \
    RADEDIT_EXTENSIONS=.rad \
    RADEDIT_SAUVEGARDE=dossier_cache \
    HOME=/tmp \
    PYTHONUNBUFFERED=1

EXPOSE 8080
CMD ["python", "/opt/radedit/rad_web.py", "--server", "--host", "0.0.0.0", "--port", "8080"]
