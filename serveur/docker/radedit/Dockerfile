# =============================================================================
# SimulHub serveur — image « radedit » — serveur/docker/radedit/Dockerfile
# Version : 1.3 (2026-12-22 : manifeste pip) ; 1.2 (2026-12-18) — 1.2 : copie aussi radcoeur/ (chantier R) ; 1.1 : déplacé dans serveur/docker/, contenu inchangé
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

COPY serveur/docker/radedit/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /opt/radedit
COPY outils/RadEdit/rad_*.py outils/RadEdit/rad_config.ini ./
# Chantier R (2026-12-18) : le cœur sans Qt est dans le paquet commun
# radcoeur/, copié à côté de rad_web.py (rad_racine Q1 : rien à ajouter à
# sys.path, le dossier du script y est déjà).
COPY radcoeur/ ./radcoeur/
RUN chmod -R a+rX /opt/radedit

ENV RADEDIT_RACINE=/etudes \
    RADEDIT_EXTENSIONS=.rad \
    RADEDIT_SAUVEGARDE=dossier_cache \
    HOME=/tmp \
    PYTHONUNBUFFERED=1

EXPOSE 8080
CMD ["python", "/opt/radedit/rad_web.py", "--server", "--host", "0.0.0.0", "--port", "8080"]
