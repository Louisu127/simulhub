<!-- Version de ce fichier : 1.43 (2026-12-25 : ancienne étude exemple retirée) ; 1.42 (2026-12-25 : version 8.0, lien vers le guide de l'utilisateur) ; 1.41 (2026-12-24 : OpenCourant proposé par l'installateur) ; 1.40 (2026-12-22 : préprocesseur intégré à main) ; 1.39 (2026-12-22 : transitions hexas / tétras) ; 1.38 (2026-12-22 : refonte complète FR/EN) ; 1.37 (2026-12-22 : dépendances et plan du dépôt, parcours natif) ; 1.36 (2026-12-20), pour SimulHub 7.5 en cours ; 1.36 : points de référence et liaisons rigides (/RBODY, /RBE2, /RBE3), sélection de points et de pièces entières ; 1.35 : onglet Modèle de la CAO, matériaux et conditions posés sur la CAO, « Écrire le starter » (hub_definitions_cao) ; 1.34 : arbre de construction du maillage façon PrePoMax (onglets Géométrie / Maillage / Modèle) ; 1.33 : révolution complète depuis un quart, assemblages (pièces collées, contacts) ; 1.32 : hexas par balayage depuis une face (C3D8) ; 1.31 : sélections nommées écrites aussi en *SURFACE (/SURF/SEG après inp2rad) ; 1.30 : maillage tétraédrique d'une CAO et écriture du .inp (hub_maillage_cao) ; 1.29 : sélections nommées et fichier modèle SimulHub .shm (hub_fichier_modele) ; 1.28 : géométrie CAO (STEP, IGES, BREP) lue par Gmsh dans la page Modèle (mailleur/) ; 1.27 : face entière par angle dans la page Modèle (hub_faces) ; 1.26 : sélection à la souris dans la page Modèle (nœuds au cadre, faces au clic, /GRNOD/NODE, /SURF/SEG) ; 1.25 : blocage et vitesse initiale depuis la page Modèle (hub_gui_condition) ; 1.24 : page Modèle réagencée (arbre par type, fiche, modifications en bas) ; 1.23 : bibliothèques modifiables depuis la page Modèle (hub_bib_materiaux, hub_bib_contacts) ; 1.22 : page Modèle, contacts ; 1.21 : page Modèle, matériau de la bibliothèque ; 1.20 : page Modèle, changer matériau et propriété d'une pièce, original dans _inp2rad ; 1.19 : cœur de RadEdit partagé (radcoeur/), RadEdit sur le Python de SimulHub ; 1.18 : assistant de courbes dans l'établi commun ; 1.17 : établi commun de l'analyse (hub_etabli) ; 1.16 : rail rangé Pré / Calcul / Post et barre d'étude (hub_gui_contexte) ; 1.15 : voir un modèle .rad / .inp dans la vue 3D (hub_maillage, hub_modele, hub_gui_modele) ; 1.14 : courbe d'une sonde (hub_serie, h5py) ; 1.13 : vue 3D, déformée, sonde, min / max ; 1.12 : setup.exe et page Mises à jour ; 1.11 : onglet Outils externes ; 1.10 : réglages personnels dans hub_config_local.ini, version affichée ; 1.9 : libellés du .ini (libelle_en) et messages du cœur traduits ; 1.8 : interface du bureau et du serveur en français ou en anglais ; 1.7 : interface de RadEdit en anglais, sans catalogue ; 1.6 : socle de traduction de l'interface (hub_langue, langues/) ; 1.5 : lien vers la traduction anglaise README.en.md ; 1.4 : page Vue 3D du bureau ; 1.3 : paquet commun vue3d/ ; 1.1 : licence MIT, dépôt public ; 1.2 : section « Ce que SimulHub vous apporte », serveur démarré pour de vrai -->
# SimulHub

**De la géométrie aux résultats de simulation mécanique.**

[English version](README.en.md) · [Téléchargements](https://github.com/Louisu127/simulhub/releases) · [Guide de l'utilisateur](docs/utilisateur/README.md) · [Documentation](docs/README.md) · [Signaler un problème](https://github.com/Louisu127/simulhub/issues)

SimulHub est un environnement libre de préparation, de pilotage et de post-traitement de simulations par éléments finis. Il réunit le préprocesseur 3D, la gestion des études et l'exploitation des résultats dans une même application, avec un parcours dédié à la dynamique explicite sous OpenCourant/OpenRADIOSS.

SimulHub ne remplace pas le solveur : il construit son modèle, prépare ses fichiers d'entrée, pilote son exécution et facilite la lecture de ses résultats.

> **État de la branche `main`** — Le préprocesseur natif est intégré et en cours d'essais. Les fonctionnalités décrites ici sont présentes, mais ne sont pas toutes validées sur Windows et avec le solveur réel. Le préprocesseur natif est disponible à partir de la version 8.0 ; la 7.5 et les précédentes proposent le parcours historique. Consulter la [feuille de route](collaboration/ROADMAP.md) avant de choisir une version.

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

La couverture exacte dépend de la famille d'éléments, du catalogue de cartes et des options du solveur. Voir [éléments](collaboration/ELEMENTS.md), [contacts et liaisons](collaboration/CONTACTS.md) et [avancement par fonctionnalité](collaboration/ROADMAP.md).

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

[Découvrir RadEdit](outils/RadEdit/README.md)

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

Le manifeste Python du bureau est [requirements.txt](requirements.txt). Hormis OpenCourant, proposé par l'installateur, les solveurs et les autres outils externes s'installent séparément selon le parcours. Le convertisseur VTKHDF est livré sous forme de source. Voir le [guide des dépendances](docs/DEPENDANCES.md).

### Première étude

1. Ouvrir **Réglages** et déclarer les racines d'études ainsi que les chemins des outils et les variables d'environnement nécessaires.
2. Sélectionner un projet et une étude. Dans chaque racine, SimulHub reconnaît les dossiers du premier niveau comme projets et ceux du deuxième comme études ; les noms commençant par `_` sont ignorés.
3. Importer une géométrie, ouvrir le préprocesseur, mailler et définir les entités du modèle.
4. Enregistrer l'étude et générer les deux fichiers RAD après les contrôles préalables.
5. Lancer le Starter, puis l'Engine après examen du listing. Convertir et exploiter les résultats.

Six [études de démonstration](docs/demonstrations.md) sont livrées dans le projet « Demonstrations ». Elles vont de la CAO aux courbes, avec les valeurs attendues ; les résultats s'obtiennent en lançant le calcul.

### Configuration et mises à jour

Les réglages personnels sont dans `hub_config_local.ini`. Le fichier `hub_config.ini` livré décrit le pipeline et peut être remplacé lors d'une mise à jour. Pour l'installation des outils externes depuis une archive, utiliser l'onglet correspondant des Réglages.

Dans **Réglages → Mises à jour**, choisir le canal stable (releases) ou développement (branche `main`). Le programme conserve les versions précédentes dans `_maj/` et propose une restauration. Les dépendances sont réinstallées lorsque leur manifeste change. Le journal de mise à jour se trouve dans `_maj/journal.txt`.

## Le serveur

Le serveur permet d'exécuter des calculs sur une machine dédiée à travers une stack Docker Compose : application SimulHub, PrePoMax sous Wine, RadEdit web et proxy Caddy. Les résultats restent sur le serveur. Cette édition ne dispose pas encore de toutes les fonctions du bureau ; elle est prévue pour un seul utilisateur à la fois.

- [Installation du serveur](docs/serveur/INSTALLATION_SERVEUR.md)
- [Mise à jour du serveur](docs/serveur/MISE_A_JOUR.md)

Une mise à jour de la stack redémarre les conteneurs : ne pas la lancer pendant un calcul.

## Développement

| Dossier | Responsabilité |
|---|---|
| [bureau/](bureau/) | Interface et édition du modèle |
| [mailleur/](mailleur/) | Préprocesseur, persistance, Gmsh et génération RAD |
| [coeur/](coeur/) | Gestion des études, pipeline et services |
| [radcoeur/](radcoeur/) | Cartes RAD, unités et bibliothèques |
| [vue3d/](vue3d/) | Rendu des maillages et résultats |
| [serveur/](serveur/) | Application web, services et conteneurs |
| [outils/](outils/) | RadEdit Legacy et convertisseurs |
| [tests/](tests/) · [jeux_essai/](jeux_essai/) | Tests et données de référence |

Depuis la racine, avec l'interpréteur dédié à SimulHub :

```text
python -m bureau.hub_gui
python -m pytest
python -m pytest -k courbes
python outils/langues/maj_catalogues.py simulhub --verifier
```

Sous Windows, `Lancer_tests.bat` permet aussi de lancer les tests. Les nouveaux tests SimulHub suivent le motif `test_hub_*.py` ; RadEdit dispose de sa propre suite. Les contrôles automatisés vérifient notamment les données, la génération des fichiers et les régressions : ils ne constituent pas une validation physique d'une simulation.

Avant de contribuer : lire la [carte de l'architecture](docs/ARCHITECTURE.md), les [conventions](collaboration/CONVENTIONS.md) et le [journal de collaboration](collaboration/JOURNAL.md). Chaque lot part de `main` à jour et y revient par une PR.

## Documentation

- [Sommaire des guides](docs/README.md)
- [Dépendances et outils externes](docs/DEPENDANCES.md)
- [Études de démonstration](docs/demonstrations.md)
- [Architecture du dépôt](docs/ARCHITECTURE.md)
- [Suivi du chantier](collaboration/ROADMAP.md)

## Licences

SimulHub et RadEdit sont distribués sous [licence MIT](LICENSE). Les composants tiers restent soumis à leur propre licence :

- Icônes Lucide / Feather : ISC / MIT, notices dans [hub_icones.py](bureau/hub_icones.py).
- INP2RAD (Altair Engineering) : MIT, notice dans [inp2rad.py](outils/inp2rad/inp2rad.py).
- Convertisseur ANIM/VTKHDF (Kitware) : [Apache 2.0](outils/VTKHDF/openradioss-to-vtkhdf/LICENSE).

OpenRADIOSS/OpenCourant et Gmsh (AGPL) sont utilisés comme programmes ou processus séparés. Les bibliothèques installées et les logiciels externes conservent leurs licences respectives.
