<!-- Version de ce fichier : 1.44 (2026-12-26 : page d'accueil courte et illustrée, détail déplacé dans docs/PRESENTATION.md). Versions précédentes : docs/etat_versions.md et historique Git. Images : .github/accueil/ -->
<h1 align="center">SimulHub</h1>

<p align="center"><b>De la CAO aux courbes de résultats, pour vos calculs de dynamique explicite.</b></p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><img src="https://img.shields.io/github/v/release/Louisu127/simulhub?label=version&color=2563eb" alt="Dernière version"></a>
  <img src="https://img.shields.io/badge/Windows-64%20bits-2563eb" alt="Windows 64 bits">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-2563eb" alt="licence MIT"></a>
</p>

<p align="center">
  <a href="https://github.com/Louisu127/simulhub/releases/latest"><b>Télécharger pour Windows</b></a> ·
  <a href="docs/utilisateur/README.md">Guide de l'utilisateur</a> ·
  <a href="README.en.md">English</a>
</p>

<img src=".github/accueil/impact.fr.gif" alt="Une bille en caoutchouc s'écrase sur un mur puis rebondit, contrainte de von Mises dans la vue 3D de SimulHub" width="100%">

<p align="center"><i>Bille en caoutchouc contre un mur : calcul OpenRADIOSS relu dans la vue 3D.</i></p>

SimulHub prépare le modèle, lance le solveur [OpenCourant / OpenRADIOSS](docs/DEPENDANCES.md) et affiche les résultats, dans une seule application. Libre, en français et en anglais.

## Du fichier STEP au calcul

<img src=".github/accueil/modele.fr.gif" alt="Les étapes dans SimulHub : ouvrir la CAO, mailler, matériaux, contacts, liaisons, réglages du calcul" width="100%">

## Suivre et exploiter

<table>
  <tr>
    <td width="50%"><img src=".github/accueil/etudes.fr.png" alt="Page Études : avancement de chaque phase d'une étude" width="100%"></td>
    <td width="50%"><img src=".github/accueil/courbes.fr.png" alt="Page Courbes : force de réaction et énergie cinétique" width="100%"></td>
  </tr>
  <tr>
    <td align="center">Chaque étude montre où elle en est.</td>
    <td align="center">Dériver, filtrer et comparer les courbes.</td>
  </tr>
</table>

## Six études prêtes à lancer

Livrées avec SimulHub, avec les [résultats attendus](docs/demonstrations.md).

<table>
  <tr>
    <td align="center" width="33%"><img src=".github/accueil/demo_poutre.png" alt="Poutre en flexion"><br>Poutre en flexion</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_bille.png" alt="Bille sur plaque"><br>Bille sur plaque</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_elastomere.png" alt="Compression d'un élastomère"><br>Compression d'un élastomère</td>
  </tr>
  <tr>
    <td align="center" width="33%"><img src=".github/accueil/demo_levier.png" alt="Levier sur pivot"><br>Levier sur pivot</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_traction.png" alt="Traction jusqu'à rupture"><br>Traction jusqu'à rupture</td>
    <td align="center" width="33%"><img src=".github/accueil/demo_tube.png" alt="Écrasement de tube"><br>Écrasement de tube</td>
  </tr>
</table>

## Installer

1. Télécharger `SimulHub-<version>-setup.exe` depuis la [dernière version](https://github.com/Louisu127/simulhub/releases/latest).
2. Le lancer, sans droits administrateur, et cocher **OpenCourant** pour installer aussi le solveur.
3. Suivre le [premier calcul](docs/utilisateur/premier_calcul.md).

> Le préprocesseur est récent : toutes ses fonctions ne sont pas encore validées sous Windows avec le solveur réel. Voir l'[avancement](collaboration/ROADMAP.md).

## En savoir plus

- [Fonctionnalités en détail, version serveur, développement](docs/PRESENTATION.md)
- [Toute la documentation](docs/README.md)
- [RadEdit](outils/RadEdit/README.md), l'éditeur de fichiers `.rad`
- [Signaler un problème](https://github.com/Louisu127/simulhub/issues)

## Licences

SimulHub et RadEdit sont distribués sous [licence MIT](LICENSE). Les composants tiers restent soumis à leur propre licence :

- Icônes Lucide / Feather : ISC / MIT, notices dans [hub_icones.py](bureau/hub_icones.py).
- INP2RAD (Altair Engineering) : MIT, notice dans [inp2rad.py](outils/inp2rad/inp2rad.py).
- Convertisseur ANIM/VTKHDF (Kitware) : [Apache 2.0](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE).

OpenRADIOSS/OpenCourant et Gmsh (AGPL) sont utilisés comme programmes ou processus séparés. Les bibliothèques installées et les logiciels externes conservent leurs licences respectives.
