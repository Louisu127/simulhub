<!-- File version: 1.2 (2026-12-26). Translated from MISE_A_JOUR.md version 2.4. When the French guide changes, update this file and the version above (tests/test_hub_traductions.py checks it). -->
# SimulHub server — automatic update

*[Version française](MISE_A_JOUR.md)*

This replaces building the images on the server (`serveur/docker/construire_images.sh`, which remains usable as a fallback).

## The principle

```
public GitHub repository (SimulHub code, MIT licence)
   │  tag "v7.4" or "7.4" (GitHub release) = a released version
   ▼
GitHub Actions: builds the 4 images, stores them on ghcr.io (public)
   │  only if all 4 were built:
   ▼
"deploiement" branch: docker-compose.yml pointing to these images
   │  Portainer watches this branch every 5 minutes
   ▼
server: Portainer downloads the new images and restarts the stack
```

- An ordinary code push (to `main`) **changes nothing** on the server. Only a tag such as `v7.5` or `7.5` releases a version.
- A pre-release (`v8.0-pre1`, with a hyphen) builds the Windows installer but **does not touch** the server. The tag must match the content of the `VERSION` file.
- If an image fails to build, the `deploiement` branch does not move: the server keeps the previous version.
- Studies, settings and the Wine prefix live in `/srv/simulhub`: they do not move.
- **An update restarts the containers: a running computation is lost** (marked "interrompu", interrupted). Only release a version when no run is in progress.

## Set-up

Image check and Portainer stack: see [INSTALLATION_SERVEUR.en.md](INSTALLATION_SERVEUR.en.md), steps 1 and 4.

### Check after a release

- `https://<server>:7070` opens.
- **Réglages** (Settings) > Informations: the application version matches.
- In Portainer, the stack shows the `deploiement` reference and the latest commit "Déploiement de la version …" (Deployment of version …).

## Day to day

- When a delivery is ready, the maintainer creates a GitHub release with the tag (`v7.5` or `7.5`).
- Allow 15 to 30 minutes the first time (building PrePoMax and OpenCourant), then a few minutes thanks to the cache, plus at most 5 minutes for Portainer to notice.
- To follow the build: **Actions** tab of the repository on GitHub.
- To update right away, without waiting 5 minutes: in Portainer, stack `simulhub` > **Pull and redeploy**.
- To go back to a previous version: in Portainer, the stack's **Editor** tab is of no use (the stack follows git). Publish the compose file of the wanted version again on the `deploiement` branch (re-run the workflow for that version).

## When the application reports a newer `.ini`

An update never replaces your settings, `/srv/simulhub/donnees/hub_config_serveur.ini`. As long as this file is old, the application shows a message and **keeps the old pipeline**.

1. Write down what you changed in this file, for example `OMP_NUM_THREADS`.
2. Rename it, for example to `hub_config_serveur.ancien.ini`.
3. In Portainer, restart the `simulhub-appli` container while no computation is running. The new file is created.
4. Copy your settings over, then restart once more.

With `.ini` 1.6, the "Export .inp" phase is gone. Its statuses and comments stay in the studies but are no longer shown.

## Changing the OpenCourant version

The solver is pinned in `serveur/docker/simulhub/Dockerfile` (`OPENCOURANT_IMAGE`): dated tag and digest. To change it, edit both, release a SimulHub version, then rerun a reference computation and compare. Without this step the server keeps the same solver, including its defects.

## Troubleshooting

| Symptom | Where to look |
|---|---|
| Nothing changes after a release | **Actions** tab of the repository: a red build leaves the server on the old version (this is intended) |
| Portainer: "unauthorized" or "denied" on ghcr.io | An image stayed private (often a NEW image): make it public (INSTALLATION_SERVEUR.en.md, step 1) |
| Portainer: cannot read the repository | The repository became private again: see INSTALLATION_SERVEUR.en.md, step 2 |
| A version does not start | Container logs in Portainer; release the previous version again |

## Limits and costs

- Image storage on ghcr.io is **free for now**: GitHub says so and promises one month's notice before any change ([GitHub documentation](https://docs.github.com/en/billing/concepts/product-billing/github-packages)). If this changes, building on the server (`construire_images.sh`) remains possible.
- GitHub Actions minutes are free for a public repository. If the repository became private again, they would be limited each month (a release uses a few dozen at most).
