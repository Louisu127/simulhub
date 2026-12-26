<!-- File version: 1.38 (2026-12-26: short illustrated home page, details moved to docs/PRESENTATION.en.md). Translated from README.md version 1.44. -->
<h1 align="center">SimulHub</h1>

<p align="center"><b>From CAD to result curves, for your explicit dynamics simulations.</b></p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><img src="https://img.shields.io/github/v/release/Louisu127/simulhub?label=version&color=2563eb" alt="Latest version"></a>
  <img src="https://img.shields.io/badge/Windows-64%20bits-2563eb" alt="Windows 64 bits">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2563eb" alt="license MIT"></a>
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><b>Download for Windows</b></a> ·
  <a href="docs/utilisateur/README.md">User guide (in French)</a> ·
  <a href="README.md">Français</a>
</p>

<img src=".github/accueil/impact.en.gif" alt="A rubber ball flattens against a wall and bounces back, von Mises stress in the SimulHub 3D view" width="100%">

<p align="center"><i>Rubber ball against a wall: OpenRADIOSS run, shown in the 3D view.</i></p>

SimulHub builds the model, runs the [OpenCourant / OpenRADIOSS](docs/DEPENDANCES.md) solver and displays the results, in a single application. Open source, in English and French.

## From a STEP file to a run

<img src=".github/accueil/modele.en.gif" alt="The steps in SimulHub: open the CAD, mesh, materials, contacts, joints, run settings" width="100%">

## Track and analyze

<table>
  <tr>
    <td width="50%"><img src=".github/accueil/etudes.en.png" alt="Studies page: progress of each phase of a study" width="100%"></td>
    <td width="50%"><img src=".github/accueil/courbes.en.png" alt="Curves page: reaction force and kinetic energy" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Each study shows how far it has got.</td>
    <td align="center">Differentiate, filter and compare curves.</td>
  </tr>
</table>

## Six studies ready to run

Shipped with SimulHub, with the [expected results](docs/demonstrations.md) (in French).

<table>
  <tr>
    <td align="center" width="33%"><img src=".github/accueil/demo_poutre.png" alt="Beam bending"><br>Beam bending</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_bille.png" alt="Ball on plate"><br>Ball on plate</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_elastomere.png" alt="Elastomer compression"><br>Elastomer compression</td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src=".github/accueil/demo_levier.png" alt="Lever on a pivot"><br>Lever on a pivot</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_traction.png" alt="Tensile test to failure"><br>Tensile test to failure</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_tube.png" alt="Tube crushing"><br>Tube crushing</td>
  </tr>
</table>

## Install

1. Download `SimulHub-<version>-setup.exe` from the [latest release](https://github.com/Louisu127/simulhub/releases/latest).
2. Run it, no administrator rights needed, and tick **OpenCourant** to install the solver too.
3. Follow the [first run](docs/utilisateur/premier_calcul.md) (in French).

> The preprocessor is recent: not all of its features have been validated on Windows with the real solver yet. See the [roadmap](collaboration/ROADMAP.md) (in French).

## Learn more

- [Detailed features, server edition, development](docs/PRESENTATION.en.md)
- [All documentation](docs/README.md)
- [RadEdit](outils/RadEdit/README.en.md), the `.rad` file editor
- [Report an issue](https://github.com/Louisu127/simulhub/issues)

## Licenses

SimulHub and RadEdit are distributed under the [MIT license](LICENSE). Third-party components retain their own licenses:

- Lucide / Feather icons: ISC / MIT, notices in [hub_icones.py](bureau/hub_icones.py).
- INP2RAD (Altair Engineering): MIT, notice in [inp2rad.py](outils/inp2rad/inp2rad.py).
- ANIM/VTKHDF converter (Kitware): [Apache 2.0](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE).

OpenRADIOSS/OpenCourant and Gmsh (AGPL) are used as separate programs or processes. Installed libraries and external software retain their respective licenses.
