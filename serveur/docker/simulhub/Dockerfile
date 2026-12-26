# =============================================================================
# SimulHub serveur — image « simulhub » — serveur/docker/simulhub/Dockerfile
# Version : 1.6 (2026-12-26) — 1.6 : version d'OpenCourant figée (K1) ;
# 1.5 (2026-12-25) : inp2rad.py de SimulHub gardé, jamais remplacé (K4) ;
# 1.4 (2026-12-16) : copie des catalogues de traduction langues/ ;
# 1.3 : copie du paquet commun vue3d/ (vue 3D partagée avec le bureau) ;
# 1.2 (2026-12-14) — 1.1 : dépôt rangé en paquets (coeur/, serveur/appli/) ;
# 1.2 : preparer_dossiers.sh (service « preparation » de la stack, SimulHub 7.4)
# =============================================================================
# CONTEXTE POUR REPRISE DU CODE
#
# Rôle : l'appli web SimulHub (trame) ET le solveur OpenCourant dans le même
# conteneur, parce que les calculs sont lancés par hub_travaux comme des
# processus locaux (décision D3 : solveur dans le conteneur simulhub).
#
# Construite DEPUIS l'image officielle OpenCourant (Rocky Linux 9) :
#   - starter, engine, engine_ompi sont déjà dans le PATH (liens courts) ;
#   - les convertisseurs anim_to_vtk et th_to_csv n'ont pas de nom court :
#     on en crée un ici, s'ils existent ;
#   - RAD_CFG_PATH, OMP_STACKSIZE, LD_LIBRARY_PATH sont déjà posés.
# Contexte de construction : le dossier SimulHub entier (voir
# construire_images.sh), pour copier les modules du cœur commun.
#
# Invariants :
#   K1. Changer de version d'OpenCourant = reconstruire cette image avec un
#       autre OPENCOURANT_IMAGE. Rien d'OpenCourant n'est copié à la main.
#       (1.6) L'image est désignée par son étiquette DATÉE et son empreinte,
#       jamais par « latest » : deux constructions de la même version de
#       SimulHub contiennent le même solveur. L'empreinte fait foi, la date
#       est là pour la lecture. Changer les deux ensemble, puis refaire un
#       calcul de référence (docs/serveur/MISE_A_JOUR.md).
#   K2. Un convertisseur introuvable dans l'image est SIGNALÉ à la
#       construction (avertissement dans le journal de construction) et à
#       l'usage (« exécutable introuvable », O3) ; il ne bloque pas le reste.
#   K3. Le .ini en service vit dans /donnees (volume) : il survit aux
#       reconstructions ; demarrer.sh ne le crée que s'il est absent.
#   K4. (1.5) inp2rad.py est celui du dépôt, avec les correctifs SimulHub
#       (IR1–IR5 : C3D20 et C3D15 -> /BRIC20). Celui d'OpenCourant n'est
#       jamais copié par-dessus : de la 7.4 à la 8.0 il l'était, et le
#       serveur perdait ces correctifs sans message. Pour reprendre une
#       version amont, suivre l'en-tête de outils/inp2rad/inp2rad.py.
# =============================================================================

ARG OPENCOURANT_IMAGE=ghcr.io/opencourant/opencourant:latest-20261011@sha256:31f53aab37da92e77831e6d276280cac34dfa9b415d3e3f7d495c3b07b2b8093
FROM ${OPENCOURANT_IMAGE}

LABEL org.opencontainers.image.title="simulhub-serveur" \
      org.opencontainers.image.version="7.4"

# Python 3.12 (dépôt AppStream de Rocky 9) avec tkinter, qu'inp2rad.py
# importe au chargement ; bibliothèques graphiques minimales pour VTK (vues
# 3D : le rendu se fait dans le navigateur, mais VTK crée une fenêtre).
RUN dnf -y install python3.12 python3.12-pip python3.12-tkinter \
        mesa-libGL mesa-libEGL libXrender libXcursor libXft libXinerama \
        fontconfig findutils \
 && dnf clean all && rm -rf /var/cache/dnf

RUN python3.12 -m venv /opt/venv
COPY serveur/docker/simulhub/requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

# Cœur commun (paquet coeur/) et appli web (paquet serveur.appli). Le paquet
# bureau/ (Qt) n'est pas copié : serveur/appli/ ne l'importe jamais. Les
# modules s'importent depuis /opt/simulhub, racine des paquets (demarrer.sh
# s'y place avant « python -m serveur.appli.hub_web »).
WORKDIR /opt/simulhub
COPY hub_config_serveur.ini ./
COPY coeur ./coeur
COPY vue3d ./vue3d
COPY langues ./langues
COPY serveur/__init__.py ./serveur/__init__.py
COPY serveur/appli ./serveur/appli
COPY jeux_essai ./jeux_essai
COPY outils/inp2rad ./outils/inp2rad
COPY outils/VTKHDF/AnimToVTKHDF.py ./outils/VTKHDF/AnimToVTKHDF.py
COPY outils/VTKHDF/openradioss-to-vtkhdf ./outils/VTKHDF/openradioss-to-vtkhdf
RUN /opt/venv/bin/pip install --no-cache-dir ./outils/VTKHDF/openradioss-to-vtkhdf

# K2 : noms courts des convertisseurs. inp2rad.py n'est pas concerné (K4).
RUN set -e; cd /opt/OpenCourant/exec; \
    for outil in anim_to_vtk th_to_csv; do \
      cible=$(ls ${outil}_linux64* ${outil}_linuxa64* 2>/dev/null | grep -v '_sp$' | head -n 1 || true); \
      if [ -n "$cible" ]; then ln -sf "$cible" "$outil"; echo "Lien $outil -> $cible"; \
      else echo "AVERTISSEMENT : $outil introuvable dans /opt/OpenCourant/exec"; fi; \
    done

COPY serveur/docker/simulhub/demarrer.sh serveur/docker/simulhub/preparer_dossiers.sh /usr/local/bin/
RUN chmod 755 /usr/local/bin/demarrer.sh /usr/local/bin/preparer_dossiers.sh && chmod -R a+rX /opt/simulhub /opt/venv

ENV PATH=/opt/venv/bin:${PATH} \
    SIMULHUB_INI=/donnees/hub_config_serveur.ini \
    HOME=/tmp \
    PYTHONUNBUFFERED=1

EXPOSE 8080
WORKDIR /etudes
CMD ["/usr/local/bin/demarrer.sh"]
