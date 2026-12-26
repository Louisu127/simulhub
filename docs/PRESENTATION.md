<!-- Version de ce fichier : 1.0 (2026-12-26 : détail retiré du README, repris sans changement) -->
# SimulHub en détail

[English version](PRESENTATION.en.md) · [Retour à l'accueil](../README.md)

Fonctionnalités, installation, serveur et développement. Pour apprendre à s'en servir, suivre le [guide de l'utilisateur](utilisateur/README.md).

> **État de la branche `main`** — Le préprocesseur natif est intégré et en cours d'essais. Les fonctionnalités décrites ici sont présentes, mais ne sont pas toutes validées sur Windows et avec le solveur réel. Le préprocesseur natif est disponible à partir de la version 8.0 ; la 7.5 et les précédentes proposent le parcours historique. Consulter la [feuille de route](../collaboration/ROADMAP.md) avant de choisir une version.

## Du modèle au calcul

```mermaid
flowchart TD
    G["Géométrie CAO / maillage"] --> P["Préprocesseur SimulHub"]
    G --> C["PrePoMax"]
    P --> M["Étude .shm + données de maillage"]
    M --> R["Starter _0000.rad + Engine _0001.rad"]
    R --> S["OpenCourant / OpenRADIOSS"]
    S --> A["Animations"]
    S --> H["Historiques temporels"]
    A --> V["VTKHDF · Vue 3D / ParaView"]
    H --> T["CSV · Courbes"]
    C --> X["CalculiX"]
    X --> Y["Résultats dans PrePoMax"]
```

Le parcours principal du bureau génère directement les deux fichiers RAD, sans conversion INP obligatoire. Le parcours PrePoMax/CalculiX reste indépendant. Les études historiques et la conversion INP2RAD restent accessibles ; **toute édition manuelle de cartes RAD passe par RadEdit Legacy**.

## Fonctionnalités

### Préprocesseur 3D

- **Géométrie et maillage** — Import STEP, IGES et BREP ; maillage volumique Gmsh, réglages indépendants par pièce, raffinements locaux, balayage et révolution selon la géométrie. Tétraèdres, hexaèdres et prismes linéaires ou quadratiques ; pyramides linéaires entre une pièce en hexas et une pièce en tétraèdres collées.
- **Construction du modèle** — Arbre de pièces et d'entités, sélection dans la vue 3D, sélections nommées persistantes, repères et points de référence.
- **Matériaux et propriétés** — Bibliothèques personnalisables, import/export, profils de matériau et de rupture, affectation des propriétés aux pièces.
- **Conditions et chargements** — Blocages, vitesses initiales, accélération volumique, pression, forces nodales ou distribuées, mouvements imposés ; moments et rotations sur les cibles prises en charge.
- **Contacts et liaisons** — Bibliothèque de types de contact (une ou plusieurs interfaces), affectation des rôles, liaisons rigides, collages, articulations et ressorts-amortisseurs.
- **Préparation du calcul** — Durée, pas de temps, mass scaling et AMS, critères d'arrêt, fréquences et variables de sortie, historiques et sections de mesure.
- **Génération native** — Sauvegarde de l'étude au format `.shm`, vérification préalable des données et génération de la paire `.rad`. Une génération ne remplace pas silencieusement des decks retouchés.

La couverture exacte dépend de la famille d'éléments, du catalogue de cartes et des options du solveur. Voir [éléments](../collaboration/ELEMENTS.md), [contacts et liaisons](../collaboration/CONTACTS.md) et [avancement par fonctionnalité](../collaboration/ROADMAP.md).

### Gestion des études et exécution

- Organisation en projets et études, classement des fichiers par phase, état d'avancement et commentaires.
- Carte du processus, lancement des outils externes depuis le fichier approprié et suivi des sorties du solveur.
- Enchaînement des conversions après calcul, file de travaux et accès aux listings.
- Pipeline configurable dans `hub_config.ini`, paramètres personnels séparés des réglages livrés.

### Post-traitement

- Vue 3D VTK : maillage, champs scalaires, animations, déformée, extrema et sondes sur les résultats disponibles.
- Conversion des animations OpenRADIOSS vers VTKHDF ; ouverture dans SimulHub ou ParaView.
- Import des historiques CSV, courbes multi-axes, opérations entre signaux, filtres CFC, spectres et exports graphiques ou tabulaires.
- Modèles de courbes réutilisables pour comparer des études et préparer des rapports.

### RadEdit Legacy

Éditeur spécialisé RAD avec coloration, navigation, insertion de cartes depuis le catalogue et bibliothèques de matériaux et de contacts. Il travaille sur les fichiers du solveur, distincts du modèle natif. Un catalogue compatible est nécessaire pour les fonctions fondées sur les définitions de cartes.

[Découvrir RadEdit](../outils/RadEdit/README.md)

## Choisir son environnement

| | Bureau | Serveur |
|---|---|---|
| Usage | Préparation et exploitation sur un PC Windows | Calcul et exploitation à distance dans le navigateur |
| Interface | Qt / PySide6 et VTK | trame et VTK |
| Préparation | Préprocesseur natif ; PrePoMax en parallèle | PrePoMax et RadEdit web ; pas de parité avec le préprocesseur natif |
| Déploiement | Installation portable ou assistant Windows | Docker Compose, administrable avec Portainer |
| Données | Études sur le disque local ou un emplacement choisi | Études sur le serveur |

Les deux applications partagent une partie de leur code, mais ne synchronisent pas automatiquement leurs études. L'interface de SimulHub est disponible en français et en anglais.

## Le bureau

### Installation

**Avec l'installateur Windows**

1. Télécharger l'assistant `SimulHub-<version>-setup.exe` depuis les [Releases](https://github.com/Louisu127/simulhub/releases).
2. Choisir le dossier d'installation, y compris sur un disque externe. L'installateur ne demande pas de droits administrateur.
3. Laisser l'assistant installer Python 3.13 et les dépendances (connexion Internet nécessaire).
4. En option, cocher **OpenCourant** : l'assistant télécharge la dernière version du solveur depuis les releases du projet (350 Mo, 1 Go sur le disque). Un solveur déjà installé n'est pas remplacé.
5. Lancer SimulHub depuis le raccourci, `Lancer_SimulHub.bat` ou `SimulHub.exe`.

**Depuis le dépôt (installation portable)**

1. Télécharger ou cloner la version voulue.
2. Placer un Python 3.13 compatible dans `python/`, ou une installation WinPython 64 bits dans `WPy64-*/`.
3. Exécuter `Installer_dependances.bat`, qui installe les paquets et vérifie leurs imports.
4. Exécuter `Lancer_SimulHub.bat`.

Le manifeste Python du bureau est [requirements.txt](../requirements.txt). Hormis OpenCourant, proposé par l'installateur, les solveurs et les autres outils externes s'installent séparément selon le parcours. Le convertisseur VTKHDF est livré sous forme de source. Voir le [guide des dépendances](DEPENDANCES.md).

### Première étude

1. Ouvrir **Réglages** et déclarer les racines d'études ainsi que les chemins des outils et les variables d'environnement nécessaires.
2. Sélectionner un projet et une étude. Dans chaque racine, SimulHub reconnaît les dossiers du premier niveau comme projets et ceux du deuxième comme études ; les noms commençant par `_` sont ignorés.
3. Importer une géométrie, ouvrir le préprocesseur, mailler et définir les entités du modèle.
4. Enregistrer l'étude et générer les deux fichiers RAD après les contrôles préalables.
5. Lancer le Starter, puis l'Engine après examen du listing. Convertir et exploiter les résultats.

Six [études de démonstration](demonstrations.md) sont livrées dans le projet « Demonstrations ». Elles vont de la CAO aux courbes, avec les valeurs attendues ; les résultats s'obtiennent en lançant le calcul.

### Configuration et mises à jour

Les réglages personnels sont dans `hub_config_local.ini`. Le fichier `hub_config.ini` livré décrit le pipeline et peut être remplacé lors d'une mise à jour. Pour l'installation des outils externes depuis une archive, utiliser l'onglet correspondant des Réglages.

Dans **Réglages → Mises à jour**, choisir le canal stable (releases) ou développement (branche `main`). Le programme conserve les versions précédentes dans `_maj/` et propose une restauration. Les dépendances sont réinstallées lorsque leur manifeste change. Le journal de mise à jour se trouve dans `_maj/journal.txt`.

## Le serveur

Le serveur permet d'exécuter des calculs sur une machine dédiée à travers une stack Docker Compose : application SimulHub, PrePoMax sous Wine, RadEdit web et proxy Caddy. Les résultats restent sur le serveur. Cette édition ne dispose pas encore de toutes les fonctions du bureau ; elle est prévue pour un seul utilisateur à la fois.

- [Installation du serveur](serveur/INSTALLATION_SERVEUR.md)
- [Mise à jour du serveur](serveur/MISE_A_JOUR.md)

Une mise à jour de la stack redémarre les conteneurs : ne pas la lancer pendant un calcul.

## Développement

| Dossier | Responsabilité |
|---|---|
| [bureau/](../bureau/) | Interface et édition du modèle |
| [mailleur/](../mailleur/) | Préprocesseur, persistance, Gmsh et génération RAD |
| [coeur/](../coeur/) | Gestion des études, pipeline et services |
| [radcoeur/](../radcoeur/) | Cartes RAD, unités et bibliothèques |
| [vue3d/](../vue3d/) | Rendu des maillages et résultats |
| [serveur/](../serveur/) | Application web, services et conteneurs |
| [outils/](../outils/) | RadEdit Legacy et convertisseurs |
| [tests/](../tests/) · [jeux_essai/](../jeux_essai/) | Tests et données de référence |

Depuis la racine, avec l'interpréteur dédié à SimulHub :

```text
python -m bureau.hub_gui
python -m pytest
python -m pytest -k courbes
python outils/langues/maj_catalogues.py simulhub --verifier
```

Sous Windows, `Lancer_tests.bat` permet aussi de lancer les tests. Les nouveaux tests SimulHub suivent le motif `test_hub_*.py` ; RadEdit dispose de sa propre suite. Les contrôles automatisés vérifient notamment les données, la génération des fichiers et les régressions : ils ne constituent pas une validation physique d'une simulation.

Avant de contribuer : lire la [carte de l'architecture](ARCHITECTURE.md), les [conventions](../collaboration/CONVENTIONS.md) et le [journal de collaboration](../collaboration/JOURNAL.md). Chaque lot part de `main` à jour et y revient par une PR.
