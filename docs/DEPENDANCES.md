# Dépendances

## Manifestes Python actifs

| Application | Manifeste utilisé par pip | Installation |
|---|---|---|
| Bureau et RadEdit Legacy | [requirements.txt](../requirements.txt) | `Installer_dependances.bat`, installeur Inno Setup et mise à jour |
| Application serveur | [serveur/docker/simulhub/requirements.txt](../serveur/docker/simulhub/requirements.txt) | Dockerfile de l'application |
| RadEdit web | [serveur/docker/radedit/requirements.txt](../serveur/docker/radedit/requirements.txt) | Dockerfile de RadEdit web |
| Convertisseur ANIM/VTKHDF | [pyproject.toml](../outils/VTKHDF/openradioss-to-vtkhdf/pyproject.toml) du projet tiers | Inclus sous forme de source ; environnement bureau ou image serveur |

La source unique des dépendances Python du bureau est maintenant
`requirements.txt`. `requirements-bureau.txt` est un alias pip
(`-r requirements.txt`) conservé pour les anciens scripts de mise à jour.
Garder les deux fichiers : lors d'une restauration vers une ancienne version
le programme de mise à jour sélectionne le manifeste de cette version.

## Bureau et développement
Python 3.13 (WinPython ou Python embarqué) ; `Installer_dependances.bat`
détecte le bon interpréteur et vérifie les imports. Alternative manuelle,
dans l'interpréteur dédié à SimulHub :

```text
python -m pip install -r requirements.txt
python -m pip check
```

| Paquet | Utilisation |
|---|---|
| PySide6 et pyside6-scintilla | Interface Qt et éditeur Legacy ; respecter ensemble leurs contraintes de version |
| numpy, matplotlib, openpyxl | Calculs de tableaux, courbes et classeurs |
| vtk, h5py | Maillages et résultats 3D, conversion et lecture VTKHDF |
| gmsh | Lecture CAO et maillage natif ; processus séparé, installé par pip et non redistribué dans le setup |
| pytest, pygments | Tests ; présents aussi sur le poste bureau |

Ne pas remplacer les manifestes par un `pip freeze` effectué au hasard
sur un poste : cela pourrait inclure des paquets étrangers au projet ou
modifier les contraintes Qt/Scintilla. Cette liste décrit les dépendances
directes et leurs contraintes existantes, pas un verrou de toutes les
dépendances transitives ; les versions résolues peuvent varier.

## Outils externes et chaîne de construction
Les exécutables OpenCourant/OpenRADIOSS, le catalogue CFG, PrePoMax/CalculiX,
ParaView et les autres outils déclarés dans `hub_config*.ini` ne sont pas des
paquets pip du bureau. Ils s'installent séparément selon le parcours choisi.
Seul OpenCourant peut être téléchargé par l'installeur Windows (case à cocher) ;
sa source est la section `[telechargement:OpenRADIOSS]` de `hub_config.ini`.
Le serveur utilise ses Dockerfiles et Docker Compose. L'installeur Windows
utilise Inno Setup et la version de Python définie dans le workflow
[installeur.yml](../.github/workflows/installeur.yml).

## Graphe de dépendances GitHub
Le nom `requirements.txt` suit le format pip recommandé dans la
[documentation GitHub](https://docs.github.com/fr/code-security/reference/supply-chain-security/dependency-graph-supported-package-ecosystems).
Les trois environnements ont chacun un manifeste directement utilisé, plutôt
qu'une liste artificielle réunissant le bureau et le serveur.

Dans GitHub : Settings → Security / Code security → Dependency graph
(si nécessaire l'activer), puis Insights → Dependency graph. Le graphe du dépôt
s'appuie sur la branche par défaut ; le changement sera donc visible après
l'intégration à cette branche et l'analyse GitHub. Les exécutables externes
et versions effectivement installées ne sont pas tous représentés par le
manifeste pip. Il ne garantit pas à lui seul un inventaire exhaustif ni une
absence de vulnérabilité.

Les mises à jour automatiques Dependabot ne sont pas activées par ce lot :
un futur choix devra tenir compte des contraintes de compatibilité et ne pas
engendrer des PR indépendantes pour les composants Qt couplés.
