<!-- Version de ce fichier : 1.45 (2026-12-26 : page d'accueil épurée). Détail : docs/PRESENTATION.md. Versions précédentes : docs/etat_versions.md. Images : .github/accueil/ -->
<p align="center">
  <img src=".github/accueil/logo.png" alt="" width="96">
</p>

<h1 align="center">SimulHub</h1>

<p align="center">
  <b>La simulation mécanique, de la CAO aux résultats.</b><br>
  Préparez, lancez et exploitez vos calculs OpenRADIOSS dans une seule application.
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><b>Télécharger</b></a>
  &nbsp;·&nbsp; <a href="docs/README.md">Documentation</a>
  &nbsp;·&nbsp; <a href="docs/demonstrations.md">Démonstrations</a>
  &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><img src="https://img.shields.io/github/v/release/Louisu127/simulhub?style=flat-square&label=version&color=2563eb" alt="Dernière version"></a>
  <img src="https://img.shields.io/badge/Windows-64_bits-2563eb?style=flat-square" alt="Windows 64 bits">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-2563eb?style=flat-square" alt="licence MIT"></a>
</p>

<p align="center">
  <img src=".github/accueil/impact.fr.webp" alt="Vue 3D de SimulHub : une bille en caoutchouc s'écrase sur un mur puis rebondit, colorée par la contrainte de von Mises" width="100%">
</p>

## Fonctionnalités

- **Préparer** : import STEP, IGES et BREP, maillage en tétraèdres ou hexaèdres, matériaux, contacts, liaisons et chargements.
- **Calculer** : génération des fichiers `.rad`, lancement du solveur et suivi des calculs.
- **Exploiter** : vue 3D animée, coupes et sondes, courbes dérivées, filtrées et comparées.
- **Organiser** : projets, études et avancement de chaque étape, lus directement dans vos dossiers.

[Toutes les fonctionnalités](docs/PRESENTATION.md)

<p align="center">
  <img src=".github/accueil/modele.fr.webp" alt="Les six étapes de préparation d'un calcul, de l'ouverture de la CAO à la génération" width="100%">
</p>

## Installation

1. Téléchargez l'assistant `setup.exe` de la [dernière version](https://github.com/Louisu127/simulhub/releases/latest).
2. Lancez-le et cochez **OpenCourant** pour installer aussi le solveur. Aucun droit administrateur n'est demandé.
3. Suivez le [premier calcul](docs/utilisateur/premier_calcul.md).

> [!NOTE]
> Le préprocesseur est récent. Toutes ses fonctions ne sont pas encore validées avec le solveur réel : voir l'[avancement](collaboration/ROADMAP.md).

## Documentation

| | |
|---|---|
| [Guide de l'utilisateur](docs/utilisateur/README.md) | Installer, modéliser, calculer, exploiter |
| [Études de démonstration](docs/demonstrations.md) | Six études livrées, avec les résultats attendus |
| [RadEdit](outils/RadEdit/README.md) | L'éditeur de fichiers `.rad` |
| [Version serveur](docs/serveur/INSTALLATION_SERVEUR.md) | Calculer sur une machine distante, depuis un navigateur |

## Contribuer

Un défaut ou une idée ? Ouvrez une [issue](https://github.com/Louisu127/simulhub/issues). Pour proposer du code, commencez par l'[architecture](docs/ARCHITECTURE.md) et les [conventions](collaboration/CONVENTIONS.md).

## Licences

SimulHub et RadEdit sont sous [licence MIT](LICENSE). Les composants tiers gardent la leur : [inp2rad](outils/inp2rad/inp2rad.py) (Altair, MIT), [convertisseur VTKHDF](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE) (Kitware, Apache 2.0), [icônes](bureau/hub_icones.py) Lucide et Feather (ISC, MIT). OpenRADIOSS, OpenCourant et Gmsh (AGPL) sont utilisés comme programmes séparés.
