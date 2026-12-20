<!-- File version: 1.30 (2026-12-20). Translated from README.md version 1.36. When README.md changes, update this file and the version above (tests/test_hub_traductions.py checks it). -->
# SimulHub

*[Version française](README.md)*

> **Language note.** SimulHub is developed in French. The user interface, the
> source code, the comments and the `.ini` keys are in French. This file and the
> other `*.en.md` files are English translations of the user documentation. An
> English user interface is planned (see [Translation](#translation)). A short
> [glossary](#glossary) at the end gives the French words you will meet in the
> folders, the `.ini` file and the interface.

SimulHub is the single entry point of a finite element mechanical simulation pipeline:

```
CAD (STEP…) ─► PrePoMax ─┬─► CalculiX (inside PrePoMax)
                         └─► .inp ─► INP2RAD ─► .rad (RadEdit) ─► starter ─► OpenRADIOSS engine
                                                                                 │
                              ParaView / 3D view ◄─ .vtkhdf ◄─ conversion ◄──────┤
                              Curves / spreadsheet ◄─ .csv  ◄─ conversion ◄──────┘
```

It sorts the files of each study by phase, tracks their state (to do, done, to redo), launches the tools and the runs, and plots the result curves. You never have to open the file explorer.

## What SimulHub does for you

A dynamic simulation is more than a run. It is a crowd of files with almost identical names, five or six programs that do not talk to each other, command lines to type again and again, and dozens of animations to convert after each run. SimulHub takes care of everything around the run, so that you keep your time for the mechanics.

**Your studies, sorted and readable at a glance.** Each study is shown as a map of the pipeline: geometry, model, `.rad`, starter, engine, conversions, post-processing. Files are sorted into the right phase automatically. Each phase carries its state (to do, done, to redo) and its dated comments. When you come back to a study three weeks later, you know where you were and why.

**One click instead of a command line.** Starter, engine, conversion of animations to `.vtkhdf` and of time histories to `.csv`: SimulHub knows the executables, the options and the environment variables. It launches them, shows the output live, and can chain the conversions on its own at the end of a run, over several studies in a row.

**The right tool for the right file.** A `.stp` or `.pmx` opens in PrePoMax, a `.rad` in RadEdit, a result in ParaView or the 3D view, a `.csv` in the curve assistant. No more file explorer.

**RadEdit, the editor that understands `.rad` files.** Syntax highlighting, analysis and navigation in the deck. Insertion of parameterised cards, materials and contact recipes from personal libraries, converted to the units of the deck.

**Report-ready curves.** CFC filters, operations between curves, scale factors, spectrum, several plots and several axes. The plot is saved as a reusable template, next to the results. Exports to PNG, JPEG, CSV or as a standalone export.

**Your results are protected.** SimulHub is read-only on simulation files. It never modifies, moves or deletes a result. The few writes it is allowed (import, curve templates and exports, RadEdit save) never overwrite anything and are checked by tests. Only exception: the Model page can edit the starter `.rad`, after a preview and a confirmation, with a backup in `_radedit/`; the original of the conversion stays in `_inp2rad/`.

**The pipeline is described in a text file, not in the code.** Phases, sorting rules, tools and paths live in a `.ini` file. To add a step or change the solver version, you change one line, with no programming.

**On your PC or on a compute server.** On the desktop, SimulHub fits on a portable SSD and runs without administrator rights. In the server version, runs happen on a dedicated machine and you work in the browser, PrePoMax included. Installation is one Portainer stack, and updates arrive on their own.

**Free software.** MIT licence. The code is in French; the desktop and server interfaces are available in French and English (Settings, "Interface language", applied at restart), and so is the user documentation.

The repository holds **two applications that share the same core**:

| | Desktop (`bureau`) | Server (`serveur`) |
|---|---|---|
| For | working on your Windows PC, from a portable SSD | running the computations on a dedicated machine, from a browser |
| Interface | PySide6 (Qt) | trame (web page), behind a Caddy proxy with a password |
| Tools | PrePoMax, OpenRADIOSS, ParaView… installed on the PC | PrePoMax under Wine (streamed to the browser), OpenCourant, 3D view and RadEdit web |
| Installation | portable folder, no administrator rights | one Docker Compose stack under Portainer |

Desktop studies and server studies are independent: nothing is synchronised.

**RadEdit**, the dedicated editor for `.rad` files, lives in `outils/RadEdit/`. It is "Legacy" since project R: its core is the shared `radcoeur/` package, it runs on SimulHub's Python, and it has its own [README](outils/RadEdit/README.en.md).

All code, comments and interfaces are in French.

---

## Repository layout

```
simulhub/
├── hub_config.ini            desktop pipeline (phases, sorting rules, tools)
├── hub_config_serveur.ini    same format, for the server (Linux paths, [serveur] section)
├── Lancer_SimulHub.bat       starts the desktop app (pythonw -m bureau.hub_gui)
├── Lancer_tests.bat          runs the tests (pytest)
├── Installer_dependances.bat installs the desktop Python packages
├── lancer_courbes.py         opens the curve assistant alone, outside SimulHub
├── lancer_vue3d.py           opens the 3D view alone, outside SimulHub
├── SimulHub.exe, .ico        desktop executable launcher and logo
├── pytest.ini
├── langues/                 translation catalogues of the interface (en/LC_MESSAGES/simulhub.po)
│
├── coeur/                    SHARED CORE: no Qt, imports neither bureau/ nor serveur/
│   ├── hub_core.py           .ini reading, file sorting, project/study model
│   ├── hub_actions.py        the only writes allowed inside studies
│   ├── hub_etat.py           phase states, comments, next step
│   ├── hub_outils.py         building tool commands and launching tools
│   ├── hub_reglages.py       preferences and rewriting of the .ini
│   ├── hub_courbes.py        curve model (reading, CFC filters, operations)
│   ├── hub_courbes_rendu.py  matplotlib drawing of curves (shared desktop/server)
│   ├── hub_travaux.py        background run queue (server)
│   ├── hub_echange.py        mailbox from SimulHub to interactive tools (server)
│   └── hub_langue.py         interface translation (gettext, .po catalogues)
│
├── vue3d/                    SHARED 3D CORE (VTK): no Qt, no trame; coeur/ does not import it
│   ├── hub_vue3d.py          3D view of a .vtkhdf (time steps, field and component, eroded elements, clip, parts, deformation scale, probe, min / max)
│   ├── hub_serie.py          value of one point over all steps (h5py), for a probe curve
│   ├── hub_maillage.py       reads the geometry of a .rad or .inp file (no VTK)
│   ├── hub_faces.py          skin of a part and whole face up to sharp edges (no VTK)
│   ├── hub_modele.py         3D view of a model before the run (colour per part, groups, click, nodes by box, faces by click, whole face)
│   └── hub_vue_geometrie.py  3D view of a CAD geometry, faces identified by their CAD number
│
├── mailleur/                 BUILT-IN MESHER (Gmsh, work in progress): Gmsh runs in a separate process
│   ├── hub_geometrie.py      format of the geometry read (faces, edges, parts), no Gmsh nor VTK
│   ├── ouvrier_gmsh.py       separate process that imports gmsh, reads and meshes the CAD file
│   ├── hub_definitions_cao.py materials, conditions, contacts, reference points and rigid links set on the CAD, added to the starter after inp2rad
│   ├── hub_fichier_modele.py SimulHub model file (.shm): source CAD, named selections, re-matching when the CAD changes
│   ├── hub_maillage_cao.py   mesh settings and result (tetrahedra, swept hexes, full revolution, glued or contacting parts), .inp writing
│   └── hub_lanceur.py        runs the worker in the background, cache of geometries already read
│
├── radcoeur/                 SHARED .rad CORE (formerly RadEdit's): standard library only, RadEdit and SimulHub
│   └── rad_cartes, rad_deck, rad_fichier, rad_unites, rad_insertion, rad_materiaux, rad_contacts, rad_edition, rad_config, rad_ressources
│
├── bureau/                   DESKTOP APPLICATION (PySide6)
│   ├── hub_gui.py            main window (rail grouped Pre / Solve / Post: Studies, Model, Runs, 3D view, Curves; Log at the bottom)
│   ├── hub_gui_contexte.py   study bar above the pages, tabs kept per study
│   ├── hub_gui_etude.py      page of one study
│   ├── hub_carte.py          pipeline map
│   ├── hub_gui_courbes.py    curve assistant (Curves page, in the shared workbench)
│   ├── hub_gui_vue3d.py      3D view page (VTK inside Qt, one sub-tab per .vtkhdf)
│   ├── hub_etabli.py         shared workbench of the analysis pages (tree, settings in collapsible sections)
│   ├── hub_gui_modele.py     Model page: pre-processing, one sub-tab per .rad, .inp or CAD file; model tree by type, sheet of the chosen item; material and property of a part can be changed, mouse selection turned into a node group, surface or condition (.rad)
│   ├── hub_gui_geometrie.py  CAD sub-tab of the Model page (read in the background, face picking, named selections, mesh construction tree, Model tab)
│   ├── hub_gui_definitions.py Model tab of the CAD: tree and cards for materials, conditions, contacts, reference points, rigid links; "Write the starter"
│   ├── hub_gui_materiau.py   "Library material" dialog of the Model page
│   ├── hub_gui_contact.py    "Library contact" dialog of the Model page
│   ├── hub_gui_condition.py  "Fixation" / "Initial velocity" dialog of the Model page
│   ├── hub_bib_materiaux.py  material library editor (Model page and RadEdit Legacy)
│   ├── hub_bib_contacts.py   contact library editor (Model page and RadEdit Legacy)
│   ├── hub_gui_reglages.py   preferences window
│   ├── hub_notes.py          dated comments on phases
│   ├── hub_moniteur.py       compact mode during a run
│   └── hub_theme.py, hub_icones.py   light/dark theme, Lucide icons
│
├── serveur/
│   ├── appli/                WEB APPLICATION (trame): never imports bureau/
│   │   ├── hub_web.py        Studies, Runs, Curves, 3D view, Text, Settings pages
│   │   ├── hub_web_courbes.py  Curves page
│   │   ├── hub_service.py    services without interface (upload, export, states, runs)
│   │   ├── hub_service_courbes.py  curve "workshop" without interface
│   │   └── hub_service_prepomax.py installation of PrePoMax from its zip
│   └── docker/               images, compose file and scripts
│       ├── docker-compose.yml      the complete stack
│       ├── simulhub/  prepomax/  radedit/  proxy/   one image per folder
│       └── construire_images.sh    build on the server (fallback)
│
├── outils/
│   ├── RadEdit/              .rad editor (Legacy, its own tests)
│   ├── inp2rad/              wrapper around inp2rad.py (.inp → .rad conversion)
│   ├── VTKHDF/               animation to .vtkhdf converter (Kitware)
│   ├── veilleur/             mailbox watcher, inside the PrePoMax container
│   └── langues/              maj_catalogues.py: updates the .po files from the code (development)
│
├── tests/                    all test_hub_*.py and conftest.py
├── jeux_essai/               real extracts used as test data (curves, 3D view)
├── docs/
│   ├── etat_versions.md      version of each file, delivery history
│   ├── contexte_projet.md    needs, architecture decisions, roadmap
│   ├── claude_journal_avancement.md
│   └── serveur/              INSTALLATION_SERVEUR.md, MISE_A_JOUR.md (+ .en.md)
├── installeur/SimulHub.iss   installation wizard (Inno Setup)
└── .github/workflows/          images.yml (server images), installeur.yml (setup.exe)
```

Modules are imported as packages: `from coeur import hub_core`, `from bureau.hub_gui_courbes import …`. The **repository root** must therefore be on Python's path. This is the case with `python -m bureau.hub_gui` run from the root, with a script at the root (`lancer_courbes.py`), and under pytest (`pythonpath = .`). Running `bureau\hub_gui.py` directly does not work.

---

## The desktop application

### Requirements

- Windows. Python 3.13: the installer puts an official embeddable Python in `python\`. An older install with WinPython in `WPy64-*\` is still recognised by the `.bat` files (`_trouver_python.bat` looks for `python\`, then `WPy64-*\`).
- The pipeline programs, installed separately: PrePoMax, OpenRADIOSS, ParaView, the VTKHDF converter. They are not in the repository.

### Installation

**With the wizard (recommended).** Download `SimulHub-<version>-setup.exe` from the repository's [Releases](https://github.com/Louisu127/simulhub/releases) page and run it. No administrator rights are needed; the folder can be on an external SSD. The wizard copies SimulHub, puts Python in `python\`, then **downloads** the packages (PySide6, numpy, matplotlib, openpyxl, vtk, pytest, pygments, listed in `requirements-bureau.txt`): Internet is needed during installation, allow several minutes. RadEdit uses the same Python (pyside6-scintilla is in the list). Shortcut in the Start menu, and on the Desktop if ticked.

**By hand.** Copy the repository folder, put a Python 3.13 in `python\` (or WinPython in `WPy64-*\`), then run `Installer_dependances.bat`, which installs `requirements-bureau.txt` and checks each import.

**Then**, in every case:

Adapt the settings in SimulHub, Settings menu:
   - Roots tab: where the studies are;
   - Tools tab: paths of the programs;
   - Environments tab: OpenRADIOSS variables, including `OMP_NUM_THREADS`.

   External programs (PrePoMax, ParaView, OpenRADIOSS, Notepad++) are installed from their downloaded zip: Settings > "External tools" tab > "Install from a zip…". SimulHub extracts them in the right place in `outils\`. An existing folder is replaced, after confirmation.

   These settings are saved in `hub_config_local.ini`, which only holds what you changed. `hub_config.ini` ships with SimulHub and is replaced by every update: do not edit it by hand any more. Coming from an older version, keep a copy of your old `hub_config.ini`, then Settings > "Import settings from an old file…". The installed version shows in the window title (`VERSION` file).

### Updates

Settings > "Updates" tab. Two channels: **stable** (latest published release) or **development** (current state of the `main` branch, less tested). "Check for updates" asks GitHub; "Download and install" prepares the new version, closes SimulHub, puts it in place and starts SimulHub again. A quiet check runs at start-up (checkbox to untick), and a new version shows in the status bar.

What an update never touches: your settings (`hub_config_local.ini`, preferences, RadEdit's personal files), `python\`, `WPy64-*\`, `exemples\`, the programs installed in `outils\` and, of course, the studies. The old version is kept in `_maj\` (the last two): a button takes you back to it. If `requirements-bureau.txt` changed, the packages are updated before the restart (Internet needed). The report of the last update is in `_maj\journal.txt`.

Paths in the `.ini` are written with three variables, so that SimulHub can move from one PC to another:

| Variable | Value |
|---|---|
| `{simulhub}` | folder that contains `hub_config.ini` |
| `{disque}` | drive letter of SimulHub (`E:`…) |
| `{outils}` | `{simulhub}\outils` |

### Starting

Double-click `Lancer_SimulHub.bat` or `SimulHub.exe`.

`SimulHub.exe` is an executable version of the `.bat`. Since the package layout (7.3.1), the desktop app starts with `-m bureau.hub_gui`. A `SimulHub.exe` built before that date may contain the old command and must then be rebuilt from the `.bat`.

### The study model

Under a root declared in the `.ini`, **every level-1 folder is a project, and every level-2 folder is a study**. There is no marker file. A folder whose name starts with `_` is ignored.

The pipeline is entirely described in `hub_config.ini`:

- `[branche:…]` (branch): common trunk, CalculiX, OpenRADIOSS;
- `[phase:…]`: INP export, `.rad`, starter, engine, conversions, post-processing;
- `[etape:…]` (step): rules that sort files by pattern, in a significant order;
- `[outil:…]` (tool): commands.

Adding a step or changing a path needs no code change.

---

## The server

### What runs

A single Docker Compose stack (`serveur/docker/docker-compose.yml`), managed with Portainer:

| Service | Image | Role |
|---|---|---|
| `preparation` | `simulhub-serveur` | creates the missing folders under `/srv/simulhub`, then stops |
| `simulhub` | `simulhub-serveur` | web application + OpenCourant solver (official image) |
| `prepomax` | `simulhub-prepomax` | PrePoMax under Wine, streamed to the browser (Selkies) |
| `radedit` | `simulhub-radedit` | RadEdit web |
| `proxy` | `simulhub-proxy` | Caddy: HTTPS, password, the only service that publishes ports |

| Port | Application |
|---|---|
| 7070 | SimulHub |
| 7071 | PrePoMax |
| 7072 | RadEdit web |

Data lives under `/srv/simulhub` (variable `DOSSIER`):

| Folder | Content |
|---|---|
| `etudes/` | the studies |
| `echange/` | mailbox to PrePoMax |
| `donnees/` | `.ini` in use, preferences, run log, exports |
| `prepomax_appli/` | PrePoMax, filled by the assistant of the Settings page |
| `prepomax_config/` | session and Wine prefix |
| `proxy/` | Caddy certificates |

### Installation and update

- **Install**: [docs/serveur/INSTALLATION_SERVEUR.en.md](docs/serveur/INSTALLATION_SERVEUR.en.md). Everything is done in Portainer and in the browser. PrePoMax is installed from **Réglages > Installer une version de PrePoMax** (Settings > Install a PrePoMax version), by uploading its Windows zip.
- **Update**: [docs/serveur/MISE_A_JOUR.en.md](docs/serveur/MISE_A_JOUR.en.md).

The update follows this path:

```
tag v7.4 (or 7.4) ─► GitHub Actions builds the 4 images (ghcr.io, public)
                  ─► "deploiement" branch: compose file pointing to these images
                  ─► Portainer (GitOps, every 5 min) restarts the stack
```

An ordinary push to `main` changes nothing on the server. **A release restarts the containers and interrupts a running computation**: only tag a release when no run is in progress.

---

## Architecture and rules

### Layers

```
bureau/  (Qt)          serveur/appli/  (trame)
      \                    /
       ├──── vue3d/ ──────┤        VTK only (shared 3D view), loaded on demand
       └──── coeur/ ──────┘        no Qt, no upward dependency
```

- `coeur/hub_core.py` imports neither Qt nor anything that starts a process.
- Write permissions are separated:
  - `hub_actions` is the only module that writes files inside studies;
  - `hub_etat` only writes its own metadata (`_simulhub/etat.json`);
  - `hub_reglages` only writes the preferences and the `.ini`.
- `tests/test_hub_paquets.py` checks these dependencies between packages.

### Read-only on studies

SimulHub never modifies, moves or deletes a simulation file. The only writes allowed are listed and tested:

- import of a file, never overwriting;
- curve templates, rewritten only if they carry a template signature;
- curve exports, never replacing;
- RadEdit save, with a copy of the previous version in `_radedit/`.

Any new write is discussed before it is coded.

### Invariants

Each module starts with a **"CONTEXTE POUR REPRISE DU CODE"** header (context for picking up the code): role, place in the architecture and **numbered invariants**. This header is the only reference. Any change that contradicts one must say so.

| Prefix | Module | Prefix | Module |
|---|---|---|---|
| I | hub_core | Q | hub_travaux |
| A | hub_actions | X | hub_echange |
| E | hub_etat | Y | veilleur_outil |
| O | hub_outils | S | hub_service |
| R | hub_reglages | F | hub_service_courbes |
| T | hub_courbes | PX | hub_service_prepomax |
| D | hub_courbes_rendu | P | hub_vue3d |
| G | hub_gui | Z | hub_web, hub_web_courbes |
| V | hub_gui_etude | K | simulhub image |
| L | hub_carte | C | proxy and compose |
| W | hub_gui_courbes | B | prepomax image |
| N | hub_notes | G1–G3 | images.yml workflow |
| M | hub_moniteur | MJ | hub_maj |
| VS | hub_version | MS | maj_simulhub |
| IN | hub_installation | IS1–IS3 | installer SimulHub.iss |
| | | WI1–WI3 | workflow installeur.yml |
| H | hub_theme | | |
| J | hub_icones | | |

RadEdit has its own prefixes, see its README.

### Versions

Each file carries its version number: header and `__version__` for Python, a comment for the others. [docs/etat_versions.md](docs/etat_versions.md) gives the version of each file and the delivery history.

---

## Development

### Tests

```
Lancer_tests.bat                 (Windows, with SimulHub's WinPython)
python -m pytest                 (from the root, elsewhere)
python -m pytest -k courbes      (only part of the suite)
```

- pytest collects `tests/test_hub_*.py`. **A new test file must be named `test_hub_<subject>.py`**, otherwise it is silently ignored.
- Interface tests run without a screen: `conftest.py` sets `QT_QPA_PLATFORM=offscreen`.
- A function added to the core comes with at least one test in `test_hub_core.py`, including an edge case.
- Parsers of OpenRADIOSS files are tested on real extracts, in `jeux_essai/`.
- RadEdit has its own suite: `outils/RadEdit/Lancer_tests.bat`.

### Conventions

- `.bat` files use **CRLF** line endings (with LF, a double-click does nothing). `.ps1` files are UTF-8 with BOM.
- Any naming or pipeline rule goes in the `.ini`, never hard-coded.
- Errors are always shown to the user, never swallowed.
- **Displayed texts**: always `tr("…")` (or `trn`, `trc`) from `coeur/hub_langue.py`, with the French text **as a literal**, and `.format()` rather than an f-string (`tr("{n} fichiers").format(n=n)`). Never run `tr()` at import time (module constant, default value of an argument): the language is not installed yet; mark the constant with `marquer("…")` and write `tr(CONSTANT)  # LG8-ok` where it is displayed. Never `tr()` on a stored value (state, key, folder name, RADIOSS keyword). After adding texts: `python outils/langues/maj_catalogues.py simulhub`, then translate the `.po` with Poedit or a text editor. `tests/test_hub_langue.py` fails if a catalogue is not up to date.
- **`.ini` labels**: every `libelle` of a branch, phase, step or tool has its `libelle_en` (and every `codes_retour` its `codes_retour_en`). Another language adds `libelle_<code>`; a missing or empty key shows the French text. Section identifiers are never translated (I21 in `hub_core`). `tests/test_hub_config_livre.py` fails if a shipped label has no English translation.
- **RadEdit** (a "Legacy" tool) has no catalogue: its interface is written directly in English. The texts of its core modules, now in `radcoeur/`, stay in French.
- Each `*.en.md` file names the version of the French file it was translated from. `tests/test_hub_traductions.py` fails when the French file has moved on without its translation.

### What is never in the repository

The `.gitignore` excludes:

- personal data: `hub_preferences.json`, `.ini` backups, `SimulHub_diagnostic.log`, `rad_favoris.json`, `rad_materiaux.json`, `rad_contacts.json`;
- embedded Python interpreters;
- `_radedit/` backups.

No licensed third-party software is included: PrePoMax, OpenRADIOSS/OpenCourant, ParaView and the RADIOSS `.cfg` files are installed separately.

---

## Status and known limits

- The desktop app has taken a real study through the whole pipeline (version 6.2). Later versions, including the 7.x graphical redesign, have not yet been tried on the real workstation.
- Server:
  - **one user at a time**, because the page state is shared between browser tabs;
  - RadEdit web only has the editor, without card insertion or libraries;
  - the 7.4 images are built by GitHub Actions, and the stack started under Portainer on 2026-12-14. The PrePoMax assistant and a real run have not yet been tried on the server.
- Tests pass on Linux (822 passed, 4 skipped in 7.4). They have not been run again on Windows since 7.2.

## Translation

- Done: English user documentation (`README.en.md`, server guides, RadEdit documentation).
- Done: an English user interface for the desktop application and the server (gettext `.po` catalogue in `langues/`), with French kept as the source language; another language only needs a new catalogue. RadEdit, now a "Legacy" tool, has its interface written directly in English, without a catalogue.
- Done: phase, branch and tool labels from `hub_config.ini` (`libelle_en` keys) and the messages produced by the core (errors, anomalies, chart methods page, 3D view). Stored values (phase states, folder names, `.ini` keys, OpenRADIOSS keywords) will never be translated, so existing studies stay readable.
- Not planned: translating the source code and its comments.

## Glossary

French words you will meet in folder names, `.ini` sections and the interface.

| French | English |
|---|---|
| bureau | desktop |
| serveur | server |
| cœur / coeur | core |
| étude / etude | study |
| projet | project |
| racine | root folder |
| branche | branch (of the pipeline) |
| phase | phase |
| étape / etape | step (a file sorting rule) |
| outil | tool |
| réglages / reglages | settings |
| préférences | preferences |
| état / etat, statut | state, status |
| à faire / fait / à refaire | to do / done / to redo |
| calcul | run, computation |
| moteur | engine (OpenRADIOSS engine run) |
| courbes | curves, time histories |
| exploitation | post-processing |
| journal | log |
| échange / echange | exchange (mailbox) |
| jeux d'essai | test data |
| livraison | delivery, release |

## Licence

SimulHub and RadEdit are distributed under the **MIT licence** ([LICENSE](LICENSE) file). Files from other authors keep their licence:

- **Lucide** icons (ISC, partly MIT via Feather): licence text in `bureau/hub_icones.py`.
- **openradioss-to-vtkhdf** (Kitware): `outils/VTKHDF/openradioss-to-vtkhdf/LICENSE`.
- **inp2rad.py** is under the MIT licence (Altair Engineering), notice at the top of the file.

Imported libraries (PySide6 under LGPL 3, pyside6-scintilla, trame, VTK, matplotlib, numpy, openpyxl) are not in the repository. OpenRADIOSS/OpenCourant (AGPL 3) is called as a separate program; the `simulhub-serveur` image takes it from the official image, whose source code is public.
