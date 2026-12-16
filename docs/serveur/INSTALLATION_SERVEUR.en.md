<!-- File version: 1.0 (2026-12-16). Translated from INSTALLATION_SERVEUR.md version 2.2. When the French guide changes, update this file and the version above (tests/test_hub_traductions.py checks it). -->
# SimulHub server — installation

*[Version française](INSTALLATION_SERVEUR.md)*

**For SimulHub 7.4.** The images are taken from ghcr.io: `simulhub-serveur`, `simulhub-prepomax`, `simulhub-radedit` and `simulhub-proxy`.

> **Language note.** The SimulHub interface is in French. Button and menu
> names are quoted in French as they appear on screen, followed by an English
> translation in parentheses.

Everything is done in Portainer and in the browser. The images are built by GitHub Actions (see [MISE_A_JOUR.en.md](MISE_A_JOUR.en.md)). **A version must therefore have been released at least once** (tag `v7.4` or `7.4`, or later), and its images must be readable without an account (step 1), before you create the stack.

## What you get

| Address | Application | Role |
|---|---|---|
| `https://<server>:7070` | SimulHub | studies, file upload, states, notes, runs, curves, 3D views, downloads, settings |
| `https://<server>:7071` | PrePoMax | PrePoMax under Wine, shown in the browser tab |
| `https://<server>:7072` | RadEdit web | editing `.rad` files, opened from SimulHub |

A single password protects the three ports. The Caddy proxy is the only container that publishes ports.

The stack has five services. At start-up, `preparation` creates the missing folders under `/srv/simulhub` then stops (state "exited 0", this is normal). Then `simulhub`, `prepomax`, `radedit` and `proxy` start.

## 1. Check that the images are public (once, after the first release)

The repository is public: Portainer reads it without a token. The images published by the workflow are attached to the repository and take its visibility: for 7.4, the four images were readable without an account as soon as they were published, with nothing to set.

To check: repository page > **Packages** (right column). Each of the four images `simulhub-serveur`, `simulhub-prepomax`, `simulhub-radedit` and `simulhub-proxy` must be marked **Public**. If one is private: **Package settings** > **Danger Zone** > **Change visibility** > **Public**. A package made public can no longer become private.

## 2. If the repository became private again

You would then need two GitHub tokens (avatar > **Settings** > **Developer settings** > **Personal access tokens**):
- a fine-grained token with **Contents: Read-only** on the repository, for the stack (step 4, "Authentication");
- a classic token with **read:packages**, declared in Portainer: **Registries** > **Add registry** > **Custom registry**, URL `ghcr.io`.

## 3. Remove old stacks

If you had installed the test kit or an earlier version, delete the matching stacks: **Stacks** > the stack > **Delete this stack**. This deletes the containers, not the data in `/srv/simulhub`, which is reused as it is.

**PrePoMax already copied by hand** into `/srv/simulhub/prepomax_appli`: it stays in use as long as no version has been installed by the assistant (step 6).

**Wine prefix from the test kit** (optional, saves 15 to 20 minutes of Wine preparation): this is the only operation that needs SSH access.

```bash
sudo cp -a /home/louis/kit_test/prepomax_config/.wine-prepomax /srv/simulhub/prepomax_config/
```

Do not copy the whole `prepomax_config` folder of the kit: its `autostart` does not start the mailbox watcher.

## 4. Create the stack

**Stacks** > **Add stack**, name `simulhub`, then **Repository**:

- Repository URL: `https://github.com/<your-login>/simulhub`
- Repository reference: `refs/heads/deploiement`
- Compose path: `docker-compose.yml`
- Authentication: **off** (public repository).
- **GitOps updates**: on. Mechanism: **Polling**, Fetch interval: `5m`.
- **Re-pull image**: on.
- **Environment variables**, in advanced mode, paste then adapt:

  ```
  SIMULHUB_HOTE=192.168.1.20
  SIMULHUB_MOTDEPASSE=choose-a-password
  SIMULHUB_UTILISATEUR=louis
  DOSSIER=/srv/simulhub
  PUID=1000
  PGID=1000
  TZ=Europe/Paris
  ```

  - `SIMULHUB_HOTE` (host) must be **exactly** what you type in the browser: the IP address of the server, or its name. The certificate is made for that name.
  - `SIMULHUB_MOTDEPASSE` (password) is the password of the three ports. It is readable in Portainer: this was chosen so that no SSH step is needed. The proxy only keeps its hash. To change it, edit the variable then **Update the stack**. A value that starts with `$2a$` or `$2b$` is taken as a bcrypt hash. In that case, each `$` must be doubled as `$$`.
  - `SIMULHUB_UTILISATEUR` is the user name asked by the browser.
  - `PUID` and `PGID` are those of the user who owns `/srv/simulhub` (command `id <user>`, often 1000).

Click **Deploy the stack**. The first time, downloading the images takes a few minutes.

If the stack does not start, open the logs of `simulhub-preparation` (folders) and of `simulhub-proxy` (missing password). These two services explain what is missing.

## 5. First access

1. Open `https://<server>:7070`. The browser warns that the certificate is not recognised: accept. Then type the user name and password.
2. Do the same **once** on `https://<server>:7071` and `https://<server>:7072`. Otherwise, links opened from SimulHub would stay blocked by the warning.

To stop seeing the warning, you can install Caddy's root certificate on your PC: `/srv/simulhub/proxy/data/caddy/pki/authorities/local/root.crt`. On Windows, double-click it, then choose "Trusted Root Certification Authorities".

## 6. Install PrePoMax

1. On your PC, download the **Windows zip** of PrePoMax from its official site. Do not unzip it.
2. In SimulHub: **Réglages** (Settings) > **PrePoMax** section > **Installer une version de PrePoMax…** (Install a PrePoMax version).
3. Choose the zip, then **Envoyer et installer** (Upload and install). SimulHub checks the zip before writing anything: it must contain a single `PrePoMax.exe`, no path leaving the folder, and must not exceed the size limit. It then unzips it into `/srv/simulhub/prepomax_appli/versions/<name>_<date>/` and puts this version in service.
4. Open `https://<server>:7071`. On first start, a Wine preparation window appears, unless you reused the kit's prefix.

For a new PrePoMax version, repeat steps 2 and 3. The last two versions are kept, and the **Utiliser** (Use) button of the PrePoMax section goes back to the previous one. A PrePoMax window already open keeps the old version; the new one is used the next time it opens.

## 7. Tour of the application

- **Create a project then a study**: left column.
- **Upload a STEP file**: at the top of the study, "Envoyer" (Upload). The file is sorted by its extension (`rangement_envoi` in the `[serveur]` section of the `.ini`). A file that already exists is never replaced.
- **Open in PrePoMax** (on a `.stp` or `.pmx`): SimulHub drops a request, and the watcher opens a **new** PrePoMax window on the file. A message confirms the opening, with an "Ouvrir" (Open) button that leads to the 7071 tab. Without an answer within 15 s, SimulHub says so and withdraws the request.
- **Lancer** (Run) a phase (starter, engine, conversions): the output scrolls live. The "Arrêter" (Stop) button stops the run.
- **RadEdit** on a `.rad`: opens RadEdit web in a new tab. "Enregistrer" (Save) keeps a copy of the previous version in `_radedit/`.
- **Courbes** (Curves) on a `.csv` or a `.courbes.json`, or the "Courbes" button of the bar: this is the desktop curve assistant, inside the page.
  - Study sources, a sheet per curve (columns, operation, CFC, factors, spectrum), several plots and Y axes.
  - Draw a rectangle on the plot to zoom, then "Figer le zoom" (Freeze zoom) to keep it in the template.
  - The template and the exports (PNG, JPEG, CSV, standalone export) are written next to the plot. They never replace a file, except when rewriting a curve template.
- **Vue 3D** (3D view) on a `.vtkhdf`: time step, field, clip, eroded elements hidden, parts hidden.
- **Text reading** of a listing, **download** of any file, **zip export** of a whole study.
- **Réglages** (Settings):
  - number of studies computed at the same time;
  - automatic chaining of conversions;
  - animation conversion tool;
  - PrePoMax installation.

The number of engine threads (`OMP_NUM_THREADS`) is set in `/srv/simulhub/donnees/hub_config_serveur.ini`, section `[environnement:opencourant]`. This file is created on first start and is never replaced again. After an update that changes the delivered `.ini`, SimulHub shows a banner that says so.

## 8. Update

See [MISE_A_JOUR.en.md](MISE_A_JOUR.en.md). In short: a version released on GitHub arrives on its own within 5 minutes. **Do not release during a run**: a running computation is lost and marked "interrompu" (interrupted).

## 9. Troubleshooting

| Symptom | Where to look |
|---|---|
| The stack does not start | Logs of `simulhub-preparation` (folders, `DOSSIER`) and of `simulhub-proxy` (empty `SIMULHUB_MOTDEPASSE`) |
| Blank page or 502 error on 7070 | Logs of `simulhub-appli` |
| "PrePoMax n'est pas installé" (PrePoMax is not installed) in the 7071 tab | Réglages > Installer une version de PrePoMax |
| The PrePoMax zip is refused | The message says why: no `PrePoMax.exe`, several, suspicious path, too big (`taille_max_prepomax` in the `.ini`) |
| "PrePoMax ne répond pas" (PrePoMax does not answer) | `/srv/simulhub/prepomax_config/veilleur.log`, and the 7071 tab (Wine still preparing?) |
| PrePoMax refuses a file | The message comes from the watcher. Accepted extensions are in `[serveur] extensions_prepomax` of the `.ini` |
| RadEdit refuses to save | The message says why: file changed on disk (H3), or character outside latin-1 (F6) |
| Certificate warning every time | `SIMULHUB_HOTE` differs from the address typed |
| 401 error in a loop | User or password differ from `SIMULHUB_UTILISATEUR` / `SIMULHUB_MOTDEPASSE` |

## Fallback: build the images on the server

If GitHub Actions can no longer be used, `serveur/docker/construire_images.sh` builds the four images over SSH, from the unzipped delivery. Then paste `serveur/docker/docker-compose.yml` into a **Web editor** stack, with the same variables.

## Known limits

- **One user at a time.** Two tabs open on SimulHub (or on RadEdit) show the same thing and follow each other. RadEdit web edits one deck at a time.
- **Curves page**: one plot open at a time, and no automatic re-reading of a recomputed source ("Relire les sources" (Reload sources) button).
- **RadEdit web only has the editor.** It does not yet have card insertion or the material and contact libraries.
- **No image export of the 3D view**: use the system screenshot.
- **Never checked**:
  - the start-up of the stack;
  - the `service_completed_successfully` condition under your Portainer version.

  The application, the PrePoMax assistant, the proxy script, the Caddy configuration and the preparation script were tried outside Docker.
