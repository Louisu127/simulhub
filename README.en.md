<!-- File version: 1.36 (2026-12-25: version 8.0, link to the user guide). Translated from README.md version 1.42. -->
# SimulHub

**From geometry to mechanical simulation results.**

[Version française](README.md) · [Downloads](https://github.com/Louisu127/simulhub/releases) · [User guide (in French)](docs/utilisateur/README.md) · [Documentation](docs/README.md) · [Report an issue](https://github.com/Louisu127/simulhub/issues)

SimulHub is an open-source environment for preparing, running and post-processing finite element simulations. It brings 3D preprocessing, study management and results analysis into one application, with a dedicated explicit dynamics workflow for OpenCourant/OpenRADIOSS.

SimulHub does not replace the solver: it builds the model, prepares solver input files, manages execution and helps you interpret the output.

> **Status of the `main` branch** — The native preprocessor is merged and being tested. The features described here are present, but not all have been validated on Windows and with the real solver. The native preprocessor is available from version 8.0; version 7.5 and earlier provide the legacy workflow. Check the [roadmap](collaboration/ROADMAP.md) before choosing a version.

## From model to simulation

```mermaid
flowchart TD
    G["CAD geometry / mesh"] --> P["SimulHub preprocessor"]
    G --> C["PrePoMax"]
    P --> M["Study .shm + mesh data"]
    M --> R["Starter _0000.rad + Engine _0001.rad"]
    R --> S["OpenCourant / OpenRADIOSS"]
    S --> A["Animations"]
    S --> H["Time histories"]
    A --> V["VTKHDF · 3D view / ParaView"]
    H --> T["CSV · Curves"]
    C --> X["CalculiX"]
    X --> Y["Results in PrePoMax"]
```

The main desktop workflow generates both RAD files directly, without mandatory INP conversion. The PrePoMax/CalculiX workflow remains independent. Legacy studies and INP2RAD conversion are still accessible; **manual RAD card editing is handled by RadEdit Legacy**.

## Features

### 3D preprocessor

- **Geometry and meshing** — STEP, IGES and BREP import; Gmsh volume meshing, independent settings per part, local refinements, sweeping and revolution depending on geometry. Linear or quadratic tetrahedra, hexahedra and prisms; linear pyramids between a hex part and a tet part glued together.
- **Model building** — Part and entity tree, selection in the 3D view, persistent named selections, coordinate systems and reference points.
- **Materials and properties** — Customizable libraries, import/export, material and failure profiles, part property assignment.
- **Boundary conditions and loads** — Constraints, initial velocities, body acceleration, pressure, nodal or distributed forces and prescribed motion; moments and rotations on supported targets.
- **Contacts and connections** — Contact-type library (one or more interfaces), role assignment, rigid connections, tied interfaces, joints and spring-dampers.
- **Simulation setup** — Duration, time step, mass scaling and AMS, stop criteria, output intervals and variables, time histories and measurement sections.
- **Native generation** — Save the study as `.shm`, run preflight checks and generate both `.rad` files. Generation does not silently overwrite manually edited decks.

Exact coverage depends on the element family, card catalogue and solver options. See [elements](collaboration/ELEMENTS.md), [contacts and connections](collaboration/CONTACTS.md) and [feature status](collaboration/ROADMAP.md) (in French).

### Study management and execution

- Project and study organization, automatic file classification by phase, progress tracking and comments.
- Workflow map, launching external tools on the appropriate file, and monitoring solver output.
- Automatic post-run conversion chaining, job queue and access to solver listings.
- Configurable workflow in `hub_config.ini`, with personal settings kept separate from shipped defaults.

### Post-processing

- VTK 3D view: mesh, scalar fields, animations, deformed shapes, extrema and probes on available results.
- OpenRADIOSS animation conversion to VTKHDF; open results in SimulHub or ParaView.
- CSV history import, multi-axis plots, signal operations, CFC filtering, spectra and graphical or tabular exports.
- Reusable curve templates for comparing studies and preparing reports.

### RadEdit Legacy

A specialized RAD editor with syntax highlighting, navigation, catalogue-based card insertion and material and contact libraries. It operates on solver files, separately from the native model. A compatible card catalogue is required for catalogue-based features.

[Explore RadEdit](outils/RadEdit/README.en.md)

## Choose your environment

| | Desktop | Server |
|---|---|---|
| Use | Preparation and analysis on a Windows PC | Remote computation and analysis in a browser |
| Interface | Qt / PySide6 and VTK | trame and VTK |
| Preparation | Native preprocessor; PrePoMax alongside | PrePoMax and RadEdit web; no native preprocessor parity |
| Deployment | Portable installation or Windows installer | Docker Compose, manageable through Portainer |
| Data | Studies on a local disk or chosen location | Studies on the server |

The two applications share part of their code but do not automatically synchronize studies. The SimulHub interface is available in French and English.

## The desktop application

### Installation

**With the Windows installer**

1. Download `SimulHub-<version>-setup.exe` from [Releases](https://github.com/Louisu127/simulhub/releases).
2. Choose the installation folder, including an external drive. The installer does not require administrator privileges.
3. Let the installer set up Python 3.13 and its dependencies (Internet access is required).
4. Optionally tick **OpenCourant**: the installer downloads the latest solver version from the project's releases (350 MB, 1 GB on disk). A solver that is already installed is not replaced.
5. Start SimulHub using the shortcut, `Lancer_SimulHub.bat` or `SimulHub.exe`.

**From the repository (portable installation)**

1. Download or clone the desired version.
2. Place a compatible Python 3.13 installation in `python/`, or 64-bit WinPython in `WPy64-*/`.
3. Run `Installer_dependances.bat` to install packages and verify their imports.
4. Run `Lancer_SimulHub.bat`.

The desktop Python manifest is [requirements.txt](requirements.txt). Apart from OpenCourant, which the installer offers, solvers and other external tools must be installed separately as required by the workflow. The VTKHDF converter is provided as source code. See the [dependency guide](docs/DEPENDANCES.md) (in French).

### First study

1. Open **Settings** and configure study roots, tool paths and the required environment variables.
2. Select a project and a study. Within each root, first-level folders are recognized as projects and second-level folders as studies; names starting with `_` are ignored.
3. Import geometry, open the preprocessor, mesh the parts and define model entities.
4. Save the study and generate both RAD files after the preflight checks.
5. Run the Starter, then the Engine after reviewing the listing. Convert and analyze the results.

An [example study](docs/etude_exemple.md) is provided for exploring the workflow and curves. It uses legacy decks; the full animation is not distributed and must be regenerated.

### Configuration and updates

Personal settings are stored in `hub_config_local.ini`. The shipped `hub_config.ini` describes the workflow and may be replaced during an update. Use the external tools tab in Settings to install tools from an archive.

In **Settings → Updates**, choose the stable channel (releases) or the development channel (`main` branch). The updater keeps previous versions in `_maj/` and offers rollback. Dependencies are reinstalled when their manifest changes. The update log is located at `_maj/journal.txt`.

## The server

The server runs computations on a dedicated machine through a Docker Compose stack: SimulHub application, PrePoMax under Wine, RadEdit web and the Caddy proxy. Results stay on the server. This edition does not yet include all desktop features and is designed for one user at a time.

- [Server installation](docs/serveur/INSTALLATION_SERVEUR.en.md)
- [Server updates](docs/serveur/MISE_A_JOUR.en.md)

Updating the stack restarts the containers: do not update while a computation is running.

## Development

| Directory | Responsibility |
|---|---|
| [bureau/](bureau/) | Interface and model editing |
| [mailleur/](mailleur/) | Preprocessor, persistence, Gmsh and RAD generation |
| [coeur/](coeur/) | Study management, workflow and services |
| [radcoeur/](radcoeur/) | RAD cards, units and libraries |
| [vue3d/](vue3d/) | Mesh and results rendering |
| [serveur/](serveur/) | Web application, services and containers |
| [outils/](outils/) | RadEdit Legacy and converters |
| [tests/](tests/) · [jeux_essai/](jeux_essai/) | Tests and reference data |

From the repository root, using the Python interpreter dedicated to SimulHub:

```text
python -m bureau.hub_gui
python -m pytest
python -m pytest -k courbes
python outils/langues/maj_catalogues.py simulhub --verifier
```

On Windows, `Lancer_tests.bat` can also run the tests. New SimulHub tests use the `test_hub_*.py` naming pattern; RadEdit has its own test suite. Automated checks cover data, file generation and regressions, among other things: they do not establish the physical validity of a simulation.

Before contributing, read the [architecture map](docs/ARCHITECTURE.md), [conventions](collaboration/CONVENTIONS.md) and [collaboration log](collaboration/JOURNAL.md) (in French). Each batch of work starts from an up-to-date `main` and comes back through a PR.

## Documentation

- [Documentation index](docs/README.md)
- [Dependencies and external tools](docs/DEPENDANCES.md)
- [Example study](docs/etude_exemple.md)
- [Demonstration studies](docs/demonstrations.md) (French)
- [Repository architecture](docs/ARCHITECTURE.md)
- [Development roadmap](collaboration/ROADMAP.md)

## Licenses

SimulHub and RadEdit are distributed under the [MIT license](LICENSE). Third-party components retain their own licenses:

- Lucide / Feather icons: ISC / MIT, notices in [hub_icones.py](bureau/hub_icones.py).
- INP2RAD (Altair Engineering): MIT, notice in [inp2rad.py](outils/inp2rad/inp2rad.py).
- ANIM/VTKHDF converter (Kitware): [Apache 2.0](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE).

OpenRADIOSS/OpenCourant and Gmsh (AGPL) are used as separate programs or processes. Installed libraries and external software retain their respective licenses.
