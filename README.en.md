<!-- File version: 1.39 (2026-12-26: streamlined home page). Translated from README.md version 1.45. -->
<p align="center">
  <img src=".github/accueil/logo.png" alt="" width="96">
</p>

<h1 align="center">SimulHub</h1>

<p align="center">
  <b>Mechanical simulation, from CAD to results.</b><br>
  Prepare, run and analyze your OpenRADIOSS simulations in a single application.
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><b>Download</b></a>
  &nbsp;·&nbsp; <a href="docs/README.md">Documentation</a>
  &nbsp;·&nbsp; <a href="docs/demonstrations.md">Demonstrations</a>
  &nbsp;·&nbsp; <a href="README.md">Français</a>
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><img src="https://img.shields.io/github/v/release/Louisu127/simulhub?style=flat-square&label=version&color=2563eb" alt="Latest version"></a>
  <img src="https://img.shields.io/badge/Windows-64_bits-2563eb?style=flat-square" alt="Windows 64 bits">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2563eb?style=flat-square" alt="license MIT"></a>
</p>

<p align="center">
  <img src=".github/accueil/impact.en.webp" alt="SimulHub 3D view: a rubber ball flattens against a wall and bounces back, colored by von Mises stress" width="100%">
</p>

## Features

- **Prepare**: STEP, IGES and BREP import, tetrahedral or hexahedral meshing, materials, contacts, joints and loads.
- **Run**: `.rad` file generation, solver launch and run monitoring.
- **Analyze**: animated 3D view, sections and probes, curves you can differentiate, filter and compare.
- **Organize**: projects, studies and the progress of each step, read directly from your folders.

[All features](docs/PRESENTATION.en.md)

<p align="center">
  <img src=".github/accueil/modele.en.webp" alt="The six steps to prepare a run, from opening the CAD to generating the files" width="100%">
</p>

## Installation

1. Download the `setup.exe` installer from the [latest release](https://github.com/Louisu127/simulhub/releases/latest).
2. Run it and tick **OpenCourant** to install the solver too. No administrator rights are required.
3. Follow the [first run](docs/utilisateur/premier_calcul.md) (in French).

> [!NOTE]
> The preprocessor is recent. Not all of its features have been validated with the real solver yet: see the [roadmap](collaboration/ROADMAP.md) (in French).

## Documentation

| | |
|---|---|
| [User guide](docs/utilisateur/README.md) (in French) | Install, model, run, analyze |
| [Demonstration studies](docs/demonstrations.md) (in French) | Six studies included, with expected results |
| [RadEdit](outils/RadEdit/README.en.md) | The `.rad` file editor |
| [Server edition](docs/serveur/INSTALLATION_SERVEUR.en.md) | Run simulations on a remote machine, from a browser |

## Contributing

Found a bug or have an idea? Open an [issue](https://github.com/Louisu127/simulhub/issues). To propose code, start with the [architecture](docs/ARCHITECTURE.md) and the [conventions](collaboration/CONVENTIONS.md) (in French).

## Licenses

SimulHub and RadEdit are released under the [MIT license](LICENSE). Third-party components keep their own: [inp2rad](outils/inp2rad/inp2rad.py) (Altair, MIT), [VTKHDF converter](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE) (Kitware, Apache 2.0), Lucide and Feather [icons](bureau/hub_icones.py) (ISC, MIT). OpenRADIOSS, OpenCourant and Gmsh (AGPL) are used as separate programs.
