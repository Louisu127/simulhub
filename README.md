<!-- Version de ce fichier : 1.36 (2026-12-20), pour SimulHub 7.5 en cours ; 1.36 : points de référence et liaisons rigides (/RBODY, /RBE2, /RBE3), sélection de points et de pièces entières ; 1.35 : onglet Modèle de la CAO, matériaux et conditions posés sur la CAO, « Écrire le starter » (hub_definitions_cao) ; 1.34 : arbre de construction du maillage façon PrePoMax (onglets Géométrie / Maillage / Modèle) ; 1.33 : révolution complète depuis un quart, assemblages (pièces collées, contacts) ; 1.32 : hexas par balayage depuis une face (C3D8) ; 1.31 : sélections nommées écrites aussi en *SURFACE (/SURF/SEG après inp2rad) ; 1.30 : maillage tétraédrique d'une CAO et écriture du .inp (hub_maillage_cao) ; 1.29 : sélections nommées et fichier modèle SimulHub .shm (hub_fichier_modele) ; 1.28 : géométrie CAO (STEP, IGES, BREP) lue par Gmsh dans la page Modèle (mailleur/) ; 1.27 : face entière par angle dans la page Modèle (hub_faces) ; 1.26 : sélection à la souris dans la page Modèle (nœuds au cadre, faces au clic, /GRNOD/NODE, /SURF/SEG) ; 1.25 : blocage et vitesse initiale depuis la page Modèle (hub_gui_condition) ; 1.24 : page Modèle réagencée (arbre par type, fiche, modifications en bas) ; 1.23 : bibliothèques modifiables depuis la page Modèle (hub_bib_materiaux, hub_bib_contacts) ; 1.22 : page Modèle, contacts ; 1.21 : page Modèle, matériau de la bibliothèque ; 1.20 : page Modèle, changer matériau et propriété d'une pièce, original dans _inp2rad ; 1.19 : cœur de RadEdit partagé (radcoeur/), RadEdit sur le Python de SimulHub ; 1.18 : assistant de courbes dans l'établi commun ; 1.17 : établi commun de l'analyse (hub_etabli) ; 1.16 : rail rangé Pré / Calcul / Post et barre d'étude (hub_gui_contexte) ; 1.15 : voir un modèle .rad / .inp dans la vue 3D (hub_maillage, hub_modele, hub_gui_modele) ; 1.14 : courbe d'une sonde (hub_serie, h5py) ; 1.13 : vue 3D, déformée, sonde, min / max ; 1.12 : setup.exe et page Mises à jour ; 1.11 : onglet Outils externes ; 1.10 : réglages personnels dans hub_config_local.ini, version affichée ; 1.9 : libellés du .ini (libelle_en) et messages du cœur traduits ; 1.8 : interface du bureau et du serveur en français ou en anglais ; 1.7 : interface de RadEdit en anglais, sans catalogue ; 1.6 : socle de traduction de l'interface (hub_langue, langues/) ; 1.5 : lien vers la traduction anglaise README.en.md ; 1.4 : page Vue 3D du bureau ; 1.3 : paquet commun vue3d/ ; 1.1 : licence MIT, dépôt public ; 1.2 : section « Ce que SimulHub vous apporte », serveur démarré pour de vrai -->
# SimulHub

*[English version](README.en.md)*

SimulHub est le point d'entrée unique d'un pipeline de simulation mécanique par éléments finis :

```
CAO (STEP…) ─► PrePoMax ─┬─► CalculiX (dans PrePoMax)
                         └─► .inp ─► INP2RAD ─► .rad (RadEdit) ─► starter ─► moteur OpenRADIOSS
                                                                                 │
                              ParaView / vue 3D ◄─ .vtkhdf ◄─ conversion ◄───────┤
                              Courbes / tableur ◄─ .csv    ◄─ conversion ◄───────┘
```

Il range les fichiers de chaque étude par phase, suit leur état (à faire, fait, à refaire), lance les outils et les calculs, et trace les courbes de résultats. Il n'oblige jamais à ouvrir l'explorateur de fichiers.

## Ce que SimulHub vous apporte

Une simulation dynamique, ce n'est pas qu'un calcul. C'est une foule de fichiers aux noms presque identiques, cinq ou six logiciels qui ne se parlent pas, des lignes de commande à retaper, et des dizaines d'animations à convertir après chaque calcul. SimulHub prend en charge tout ce qui entoure le calcul, pour que vous gardiez votre temps pour la mécanique.

**Vos études, rangées et lisibles d'un coup d'œil.** Chaque étude s'affiche comme une carte du pipeline : géométrie, modèle, `.rad`, starter, moteur, conversions, exploitation. Les fichiers sont classés automatiquement dans la bonne phase. Chaque phase porte son état (à faire, fait, à refaire) et ses commentaires datés. Quand vous revenez sur une étude trois semaines plus tard, vous savez où vous en étiez et pourquoi.

**Un clic au lieu d'une ligne de commande.** Starter, moteur, conversion des animations en `.vtkhdf` et des courbes en `.csv` : SimulHub connaît les exécutables, les options et les variables d'environnement. Il lance, suit la sortie en direct, et peut enchaîner les conversions tout seul en fin de calcul, sur plusieurs études à la suite.

**Le bon outil sur le bon fichier.** Un `.stp` ou un `.pmx` s'ouvre dans PrePoMax, un `.rad` dans RadEdit, un résultat dans ParaView ou la vue 3D, un `.csv` dans l'assistant de courbes. Vous n'ouvrez plus l'explorateur de fichiers.

**RadEdit, l'éditeur qui comprend le `.rad`.** Coloration, analyse et navigation dans le deck. Insertion de cartes paramétrées, de matériaux et de recettes de contact depuis des bibliothèques personnelles, convertis dans les unités du deck.

**Des courbes prêtes pour un rapport.** Filtres CFC, opérations entre courbes, facteurs d'échelle, spectre, plusieurs graphes et plusieurs axes. Le tracé est enregistré comme un modèle réutilisable, à côté des résultats. Les exports se font en PNG, JPEG, CSV ou en export autonome.

**Vos résultats sont protégés.** SimulHub est en lecture seule sur les fichiers de simulation. Il ne modifie, ne déplace et ne supprime jamais un résultat. Les rares écritures permises (import, modèles et exports de courbes, sauvegarde de RadEdit) n'écrasent jamais rien et sont vérifiées par des tests. Seule exception : la page Modèle peut modifier le starter `.rad`, après aperçu et confirmation, avec sauvegarde dans `_radedit/` ; l'original de la conversion reste dans `_inp2rad/`.

**Le pipeline est décrit dans un fichier texte, pas dans le code.** Phases, règles de classement, outils et chemins sont dans un `.ini`. Pour ajouter une étape ou changer de version de solveur, vous modifiez une ligne, sans programmer.

**Sur votre PC ou sur un serveur de calcul.** Sur le bureau, SimulHub tient sur un SSD portable et s'utilise sans droits administrateur. En version serveur, les calculs tournent sur une machine dédiée, et vous travaillez dans le navigateur, PrePoMax compris. L'installation se fait en une stack Portainer, et les mises à jour arrivent toutes seules.

**Libre.** Licence MIT. Le code est en français ; l'interface du bureau et du serveur existe en français et en anglais (Réglages, « Langue de l'interface », appliquée au redémarrage), et la documentation utilisateur aussi (fichiers `*.en.md`).

Le dépôt contient **deux applications qui partagent le même cœur** :

| | Bureau | Serveur |
|---|---|---|
| Pour | travailler sur son PC Windows, depuis un SSD portable | lancer les calculs sur une machine dédiée, depuis un navigateur |
| Interface | PySide6 (Qt) | trame (page web), derrière un proxy Caddy avec mot de passe |
| Outils | PrePoMax, OpenRADIOSS, ParaView… installés sur le PC | PrePoMax sous Wine (diffusé dans le navigateur), OpenCourant, vue 3D et RadEdit web |
| Installation | dossier portable, sans droits administrateur | une stack Docker Compose sous Portainer |

Les études du bureau et celles du serveur sont indépendantes : rien n'est synchronisé.

**RadEdit**, l'éditeur spécialisé des fichiers `.rad`, vit dans `outils/RadEdit/`. Il est « Legacy » depuis le chantier R : son cœur est le paquet commun `radcoeur/`, il tourne sur le Python de SimulHub, et il a son propre [README](outils/RadEdit/README.md).

Tout le code, les commentaires et les interfaces sont en français.

---

## Organisation du dépôt

```
simulhub/
├── hub_config.ini            pipeline du bureau (phases, règles de classement, outils)
├── hub_config_serveur.ini    même format, pour le serveur (chemins Linux, section [serveur])
├── Lancer_SimulHub.bat       lance le bureau (pythonw -m bureau.hub_gui)
├── Lancer_tests.bat          lance les tests (pytest)
├── Installer_dependances.bat installe les paquets Python du bureau
├── lancer_courbes.py         ouvre l'assistant de courbes seul, hors de SimulHub
├── lancer_vue3d.py           ouvre la vue 3D seule, hors de SimulHub
├── SimulHub.exe, .ico        lanceur exécutable et logo du bureau
├── pytest.ini
├── langues/                 catalogues de traduction de l'interface (en/LC_MESSAGES/simulhub.po)
│
├── coeur/                    CŒUR COMMUN : aucun Qt, n'importe ni bureau/ ni serveur/
│   ├── hub_core.py           lecture du .ini, classement des fichiers, modèle projet/étude
│   ├── hub_actions.py        seules écritures permises dans les études
│   ├── hub_etat.py           statuts des phases, commentaires, prochaine étape
│   ├── hub_outils.py         construction des commandes et lancement des outils
│   ├── hub_reglages.py       préférences et réécriture du .ini
│   ├── hub_courbes.py        modèle des courbes (lecture, filtres CFC, opérations)
│   ├── hub_courbes_rendu.py  dessin matplotlib des courbes (commun bureau/serveur)
│   ├── hub_travaux.py        file des calculs en tâche de fond (serveur)
│   ├── hub_echange.py        boîte aux lettres SimulHub → outils interactifs (serveur)
│   └── hub_langue.py         traduction de l'interface (gettext, catalogues .po)
│
├── vue3d/                    CŒUR 3D COMMUN (VTK) : ni Qt, ni trame ; coeur/ ne l'importe pas
│   ├── hub_vue3d.py          vue 3D d'un .vtkhdf (pas, champ et composante, érodés, coupe, pièces, déformée, sonde, min / max)
│   ├── hub_serie.py          valeur d'un point sur tous les pas (h5py), pour la courbe d'une sonde
│   ├── hub_maillage.py       lecture de la géométrie d'un .rad ou d'un .inp (sans VTK)
│   ├── hub_faces.py          peau d'une pièce et face entière jusqu'aux arêtes vives (sans VTK)
│   ├── hub_modele.py         vue 3D d'un modèle avant calcul (couleur par pièce, groupes, clic, nœuds au cadre, faces au clic, face entière)
│   └── hub_vue_geometrie.py  vue 3D d'une géométrie CAO, faces repérées par leur numéro CAO
│
├── mailleur/                 MAILLEUR INTÉGRÉ (Gmsh, chantier en cours) : Gmsh tourne dans un processus séparé
│   ├── hub_geometrie.py      format de la géométrie lue (faces, arêtes, pièces), sans Gmsh ni VTK
│   ├── ouvrier_gmsh.py       processus séparé qui importe gmsh, lit et maille la CAO
│   ├── hub_definitions_cao.py matériaux, conditions, contacts, points de référence et liaisons rigides posés sur la CAO, ajoutés au starter après inp2rad
│   ├── hub_fichier_modele.py fichier modèle SimulHub (.shm) : CAO source, sélections nommées, recalage si la CAO change
│   ├── hub_maillage_cao.py   réglages et résultat du maillage (tétraèdres, hexas par balayage, révolution complète, pièces collées ou en contact), écriture du .inp
│   └── hub_lanceur.py        lance l'ouvrier en tâche de fond, cache des géométries déjà lues
│
├── radcoeur/                 CŒUR .rad COMMUN (ex-RadEdit) : bibliothèque standard seule, RadEdit et SimulHub
│   └── rad_cartes, rad_deck, rad_fichier, rad_unites, rad_insertion, rad_materiaux, rad_contacts, rad_edition, rad_config, rad_ressources
│
├── bureau/                   APPLICATION DE BUREAU (PySide6)
│   ├── hub_gui.py            fenêtre principale (rail rangé Pré / Calcul / Post : Études, Modèle, Calculs, Vue 3D, Courbes ; Journal en bas)
│   ├── hub_gui_contexte.py   barre d'étude au-dessus des pages, onglets rangés par étude
│   ├── hub_gui_etude.py      page d'une étude
│   ├── hub_carte.py          carte du pipeline
│   ├── hub_gui_courbes.py    assistant de courbes (page Courbes, dans l'établi commun)
│   ├── hub_gui_vue3d.py      page Vue 3D (VTK dans Qt, un sous-onglet par .vtkhdf)
│   ├── hub_etabli.py         établi commun des pages d'analyse (arbre, réglages en sections repliables)
│   ├── hub_gui_modele.py     page Modèle : pré-traitement, un sous-onglet par .rad, .inp ou CAO ; arbre du modèle par type, fiche de l'élément choisi ; matériau et propriété d'une pièce modifiables, sélection à la souris en groupe de nœuds, surface ou condition (.rad)
│   ├── hub_gui_geometrie.py  sous-onglet d'une CAO dans la page Modèle (lecture en tâche de fond, choix de faces, sélections nommées, arbre de construction du maillage, onglet Modèle)
│   ├── hub_gui_definitions.py onglet Modèle de la CAO : arbre et fiches des matériaux, conditions, contacts, points de référence, liaisons rigides ; « Écrire le starter »
│   ├── hub_gui_materiau.py   boîte « Matériau de la bibliothèque » de la page Modèle
│   ├── hub_gui_contact.py    boîte « Contact de la bibliothèque » de la page Modèle
│   ├── hub_gui_condition.py  boîte « Blocage » / « Vitesse initiale » de la page Modèle
│   ├── hub_bib_materiaux.py  éditeur de la bibliothèque de matériaux (page Modèle et RadEdit Legacy)
│   ├── hub_bib_contacts.py   éditeur de la bibliothèque de contacts (page Modèle et RadEdit Legacy)
│   ├── hub_gui_reglages.py   fenêtre des préférences
│   ├── hub_notes.py          commentaires datés des phases
│   ├── hub_moniteur.py       mode réduit pendant un calcul
│   └── hub_theme.py, hub_icones.py   thème clair/sombre, icônes Lucide
│
├── serveur/
│   ├── appli/                APPLI WEB (trame) : n'importe jamais bureau/
│   │   ├── hub_web.py        pages Études, Calculs, Courbes, Vue 3D, Texte, Réglages
│   │   ├── hub_web_courbes.py  page Courbes
│   │   ├── hub_service.py    services sans interface (envoi, export, statuts, calculs)
│   │   ├── hub_service_courbes.py  « atelier » de courbes sans interface
│   │   └── hub_service_prepomax.py installation de PrePoMax depuis son zip
│   └── docker/               images, compose et scripts
│       ├── docker-compose.yml      la stack complète
│       ├── simulhub/  prepomax/  radedit/  proxy/   une image par dossier
│       └── construire_images.sh    construction sur le serveur (secours)
│
├── outils/
│   ├── RadEdit/              éditeur .rad (Legacy, ses propres tests)
│   ├── inp2rad/              enveloppe de inp2rad.py (conversion .inp → .rad)
│   ├── VTKHDF/               convertisseur des animations vers .vtkhdf (Kitware)
│   ├── veilleur/             veilleur de la boîte aux lettres, dans le conteneur PrePoMax
│   └── langues/              maj_catalogues.py : met les .po à jour depuis le code (développement)
│
├── tests/                    tous les test_hub_*.py et conftest.py
├── jeux_essai/               extraits réels pour les tests (courbes, vue 3D)
├── docs/
│   ├── etat_versions.md      version de chaque fichier, historique des livraisons
│   ├── contexte_projet.md    besoin, décisions d'architecture, feuille de route
│   ├── claude_journal_avancement.md
│   └── serveur/              INSTALLATION_SERVEUR.md, MISE_A_JOUR.md
├── installeur/SimulHub.iss   assistant d'installation (Inno Setup)
└── .github/workflows/          images.yml (images du serveur), installeur.yml (setup.exe)
```

Les modules s'importent comme des paquets : `from coeur import hub_core`, `from bureau.hub_gui_courbes import …`. Il faut donc que la **racine du dépôt** soit dans le chemin de Python. C'est le cas avec `python -m bureau.hub_gui` lancé depuis la racine, avec un script de la racine (`lancer_courbes.py`), et sous pytest (`pythonpath = .`). Lancer `bureau\hub_gui.py` directement ne marche pas.

---

## Le bureau

### Prérequis

- Windows. Python 3.13 : l'installeur pose un Python embeddable officiel dans `python\`. Une installation plus ancienne avec WinPython dans `WPy64-*\` reste reconnue par les `.bat` (`_trouver_python.bat` cherche `python\`, puis `WPy64-*\`).
- Les logiciels du pipeline, installés à part : PrePoMax, OpenRADIOSS, ParaView, le convertisseur VTKHDF. Ils ne sont pas dans le dépôt.

### Installation

**Avec l'assistant (conseillé).** Télécharger `SimulHub-<version>-setup.exe` dans la page [Releases](https://github.com/Louisu127/simulhub/releases) du dépôt et le lancer. Aucun droit administrateur n'est demandé ; le dossier peut être sur un SSD externe. L'assistant copie SimulHub, pose Python dans `python\`, puis **télécharge** les paquets (PySide6, numpy, matplotlib, openpyxl, vtk, pytest, pygments, liste dans `requirements-bureau.txt`) : il faut Internet pendant l'installation, compter plusieurs minutes. RadEdit utilise le même Python (pyside6-scintilla est dans la liste). Raccourci dans le menu Démarrer, et sur le Bureau si coché.

**À la main.** Copier le dossier du dépôt, placer un Python 3.13 dans `python\` (ou WinPython dans `WPy64-*\`), puis lancer `Installer_dependances.bat`, qui installe `requirements-bureau.txt` et vérifie chaque import.

**Ensuite**, dans tous les cas :

Adapter les réglages dans SimulHub, menu Réglages :
   - onglet Racines : où sont les études ;
   - onglet Outils : chemins des logiciels ;
   - onglet Environnements : variables d'OpenRADIOSS, dont `OMP_NUM_THREADS`.

   Les programmes externes (PrePoMax, ParaView, OpenRADIOSS, Notepad++) s'installent depuis leur zip téléchargé : Réglages > onglet « Outils externes » > « Installer depuis un zip… ». SimulHub les extrait au bon endroit dans `outils\`. Un dossier déjà présent est remplacé, après confirmation.

   Ces réglages sont enregistrés dans `hub_config_local.ini`, qui ne contient que vos écarts. `hub_config.ini` est livré avec SimulHub et remplacé à chaque mise à jour : ne le modifiez plus à la main. Venant d'une version plus ancienne, gardez une copie de votre ancien `hub_config.ini`, puis Réglages > « Importer les réglages d'un ancien fichier… ». La version installée s'affiche dans le titre de la fenêtre (fichier `VERSION`).

### Mises à jour

Réglages > onglet « Mises à jour ». Deux canaux : **stable** (dernière release publiée) ou **développement** (état actuel de la branche `main`, moins éprouvé). « Rechercher une mise à jour » interroge GitHub ; « Télécharger et installer » prépare la nouvelle version, ferme SimulHub, la met en place puis relance SimulHub. Une recherche discrète a lieu au démarrage (case à décocher), et une nouvelle version s'annonce dans la barre d'état.

Ce qu'une mise à jour ne touche jamais : vos réglages (`hub_config_local.ini`, préférences, fichiers personnels de RadEdit), `python\`, `WPy64-*\`, `exemples\`, les programmes installés dans `outils\` et, bien sûr, les études. L'ancienne version est gardée dans `_maj\` (les deux dernières) : un bouton permet d'y revenir. Si `requirements-bureau.txt` a changé, les paquets sont mis à jour avant la relance (Internet nécessaire). Le compte rendu de la dernière mise à jour est dans `_maj\journal.txt`.

Les chemins du `.ini` s'écrivent avec trois variables, pour que SimulHub reste déplaçable d'un PC à l'autre :

| Variable | Valeur |
|---|---|
| `{simulhub}` | dossier qui contient `hub_config.ini` |
| `{disque}` | lettre du disque de SimulHub (`E:`…) |
| `{outils}` | `{simulhub}\outils` |

### Lancement

Double-clic sur `Lancer_SimulHub.bat` ou `SimulHub.exe`.

`SimulHub.exe` est une version exécutable du `.bat`. Depuis le rangement en paquets (7.3.1), le bureau se lance par `-m bureau.hub_gui`. Un `SimulHub.exe` fabriqué avant cette date peut contenir l'ancienne commande et doit alors être refait à partir du `.bat`.

### Le modèle des études

Sous une racine déclarée dans le `.ini`, **tout dossier de niveau 1 est un projet, et tout dossier de niveau 2 une étude**. Il n'y a pas de fichier repère. Un dossier dont le nom commence par `_` est ignoré.

Le pipeline est entièrement décrit dans `hub_config.ini` :

- `[branche:…]` : tronc commun, CalculiX, OpenRADIOSS ;
- `[phase:…]` : export INP, `.rad`, starter, moteur, conversions, exploitation ;
- `[etape:…]` : règles de classement des fichiers par motif, dans un ordre significatif ;
- `[outil:…]` : commandes.

Ajouter une étape ou changer un chemin ne demande aucune modification de code.

---

## Le serveur

### Ce qui tourne

Une seule stack Docker Compose (`serveur/docker/docker-compose.yml`), administrée avec Portainer :

| Service | Image | Rôle |
|---|---|---|
| `preparation` | `simulhub-serveur` | crée les dossiers manquants sous `/srv/simulhub`, puis s'arrête |
| `simulhub` | `simulhub-serveur` | appli web + solveur OpenCourant (image officielle) |
| `prepomax` | `simulhub-prepomax` | PrePoMax sous Wine, diffusé dans le navigateur (Selkies) |
| `radedit` | `simulhub-radedit` | RadEdit web |
| `proxy` | `simulhub-proxy` | Caddy : HTTPS, mot de passe, seul à publier des ports |

| Port | Appli |
|---|---|
| 7070 | SimulHub |
| 7071 | PrePoMax |
| 7072 | RadEdit web |

Les données vivent sous `/srv/simulhub` (variable `DOSSIER`) :

| Dossier | Contenu |
|---|---|
| `etudes/` | les études |
| `echange/` | boîte aux lettres vers PrePoMax |
| `donnees/` | `.ini` en service, préférences, journal des calculs, exports |
| `prepomax_appli/` | PrePoMax, rempli par l'assistant de la page Réglages |
| `prepomax_config/` | session et préfixe Wine |
| `proxy/` | certificats de Caddy |

### Installation et mise à jour

- **Installer** : [docs/serveur/INSTALLATION_SERVEUR.md](docs/serveur/INSTALLATION_SERVEUR.md). Tout se fait dans Portainer et dans le navigateur. PrePoMax s'installe depuis **Réglages > Installer une version de PrePoMax**, en envoyant son zip Windows.
- **Mettre à jour** : [docs/serveur/MISE_A_JOUR.md](docs/serveur/MISE_A_JOUR.md).

La mise à jour suit ce chemin :

```
étiquette v7.4 (ou 7.4) ─► GitHub Actions construit les 4 images (ghcr.io, publiques)
                        ─► branche « deploiement » : compose qui désigne ces images
                        ─► Portainer (GitOps, toutes les 5 min) relance la stack
```

Un envoi ordinaire sur `main` ne change rien au serveur. **Une publication relance les conteneurs et interrompt un calcul en cours** : on ne pose donc une étiquette que lorsqu'aucun calcul ne tourne.

---

## Architecture et règles

### Couches

```
bureau/  (Qt)          serveur/appli/  (trame)
      \                    /
       ├──── vue3d/ ──────┤        VTK seul (vue 3D commune), chargé à la demande
       └──── coeur/ ──────┘        aucun Qt, aucune dépendance vers le haut
```

- `coeur/hub_core.py` n'importe ni Qt ni rien qui lance un processus.
- Les droits d'écriture sont séparés :
  - `hub_actions` est seul à écrire des fichiers dans les études ;
  - `hub_etat` n'écrit que ses métadonnées (`_simulhub/etat.json`) ;
  - `hub_reglages` n'écrit que les préférences et le `.ini`.
- `tests/test_hub_paquets.py` vérifie ces dépendances entre paquets.

### Lecture seule sur les études

SimulHub ne modifie, ne déplace ni ne supprime jamais un fichier de simulation. Les seules écritures permises sont listées et testées :

- import d'un fichier, sans jamais écraser ;
- modèles de courbes, réécrits seulement s'ils portent la signature d'un modèle ;
- exports des courbes, sans jamais remplacer ;
- sauvegarde de RadEdit, avec copie de l'ancienne version dans `_radedit/`.

Toute nouvelle écriture se discute avant d'être codée.

### Invariants

Chaque module commence par un en-tête **« CONTEXTE POUR REPRISE DU CODE »** : rôle, place dans l'architecture et **invariants numérotés**. Cet en-tête est la seule référence. Toute modification qui en contredit un doit le dire.

| Préfixe | Module | Préfixe | Module |
|---|---|---|---|
| I | hub_core | Q | hub_travaux |
| A | hub_actions | X | hub_echange |
| E | hub_etat | Y | veilleur_outil |
| O | hub_outils | S | hub_service |
| R | hub_reglages | F | hub_service_courbes |
| T | hub_courbes | PX | hub_service_prepomax |
| D | hub_courbes_rendu | P | hub_vue3d |
| G | hub_gui | Z | hub_web, hub_web_courbes |
| V | hub_gui_etude | K | image simulhub |
| L | hub_carte | C | proxy et compose |
| W | hub_gui_courbes | B | image prepomax |
| N | hub_notes | G1–G3 | workflow images.yml |
| M | hub_moniteur | MJ | hub_maj |
| VS | hub_version | MS | maj_simulhub |
| IN | hub_installation | IS1–IS3 | installeur SimulHub.iss |
| | | WI1–WI3 | workflow installeur.yml |
| H | hub_theme | | |
| J | hub_icones | | |

RadEdit a ses propres préfixes, voir son README.

### Versions

Chaque fichier porte son numéro de version : en-tête et `__version__` pour le Python, commentaire pour les autres. [docs/etat_versions.md](docs/etat_versions.md) donne la version de chaque fichier et l'historique des livraisons.

---

## Développement

### Tests

```
Lancer_tests.bat                 (Windows, avec le WinPython de SimulHub)
python -m pytest                 (depuis la racine, ailleurs)
python -m pytest -k courbes      (une partie seulement)
```

- pytest collecte `tests/test_hub_*.py`. **Un nouveau fichier de tests doit s'appeler `test_hub_<sujet>.py`**, sinon il est ignoré sans message.
- Les tests d'interface tournent sans écran : `conftest.py` pose `QT_QPA_PLATFORM=offscreen`.
- Une fonction ajoutée au cœur vient avec au moins un test dans `test_hub_core.py`, dont un cas limite.
- Les analyseurs de fichiers d'OpenRADIOSS sont testés sur des extraits réels, dans `jeux_essai/`.
- RadEdit a sa propre suite : `outils/RadEdit/Lancer_tests.bat`.

### Conventions

- Fichiers `.bat` en fins de ligne **CRLF** (en LF, un double-clic ne fait rien). Fichiers `.ps1` en UTF-8 avec BOM.
- Toute règle de nommage ou de pipeline va dans le `.ini`, jamais en dur dans le code.
- Les erreurs sont toujours montrées à l'utilisateur, jamais avalées.
- **Textes affichés** : toujours `tr("…")` (ou `trn`, `trc`) de `coeur/hub_langue.py`, avec le texte français **en littéral**, et `.format()` plutôt qu'une f-string (`tr("{n} fichiers").format(n=n)`). Jamais `tr()` exécuté à l'import (constante de module, valeur par défaut d'un argument) : la langue n'est pas encore installée ; marquer la constante par `marquer("…")` et écrire `tr(CONSTANTE)  # LG8-ok` à l'affichage. Jamais `tr()` sur une valeur enregistrée (statut, clé, nom de dossier, mot-clé RADIOSS). Après avoir ajouté des textes : `python outils/langues/maj_catalogues.py simulhub`, puis traduire le `.po` avec Poedit ou un éditeur. `tests/test_hub_langue.py` échoue si un catalogue n'est pas à jour.
- **Libellés du `.ini`** : chaque `libelle` d'une branche, phase, étape ou outil a son `libelle_en` (et chaque `codes_retour` son `codes_retour_en`). Une autre langue ajoute `libelle_<code>` ; une clé absente ou vide affiche le français. Les identifiants des sections ne se traduisent jamais (I21 de `hub_core`). `tests/test_hub_config_livre.py` échoue si un libellé livré n'a pas sa traduction anglaise.
- **RadEdit** (outil « Legacy ») n'a pas de catalogue : son interface est écrite directement en anglais. Les textes de ses modules de cœur, désormais dans `radcoeur/`, restent en français.
- Chaque fichier `*.en.md` indique la version du fichier français qu'il traduit. `tests/test_hub_traductions.py` échoue quand le fichier français a avancé sans sa traduction : mettre à jour l'anglais (ou au moins sa ligne de version) dans le même envoi.

### Ce qui n'est jamais dans le dépôt

Le `.gitignore` exclut :

- les données personnelles : `hub_preferences.json`, sauvegardes du `.ini`, `SimulHub_diagnostic.log`, `rad_favoris.json`, `rad_materiaux.json`, `rad_contacts.json` ;
- les interpréteurs Python embarqués ;
- les sauvegardes `_radedit/`.

Aucun logiciel tiers sous licence n'est inclus : PrePoMax, OpenRADIOSS/OpenCourant, ParaView et les `.cfg` de RADIOSS sont installés à part.

---

## État et limites connues

- Le bureau a passé une étude réelle par tout le pipeline (version 6.2). Les versions suivantes, dont la refonte graphique 7.x, n'ont pas encore été essayées sur le poste réel.
- Serveur :
  - **un seul utilisateur à la fois**, car l'état de la page est partagé entre les onglets ;
  - RadEdit web n'a que l'éditeur, sans insertion de cartes ni bibliothèques ;
  - les images 7.4 sont construites par GitHub Actions, et la stack a démarré sous Portainer le 2026-12-14. L'assistant PrePoMax et un vrai calcul n'ont pas encore été essayés sur le serveur.
- Les tests passent sous Linux (822 passés, 4 ignorés en 7.4). Ils n'ont pas été relancés sous Windows depuis la 7.2.

## Licence

SimulHub et RadEdit sont distribués sous **licence MIT** (fichier [LICENSE](LICENSE)). Les fichiers d'autres auteurs gardent leur licence :

- Icônes **Lucide** (ISC, en partie MIT via Feather) : texte de licence dans `bureau/hub_icones.py`.
- **openradioss-to-vtkhdf** (Kitware) : `outils/VTKHDF/openradioss-to-vtkhdf/LICENSE`.
- **inp2rad.py** est sous licence MIT (Altair Engineering), mention en tête du fichier.

Les bibliothèques importées (PySide6 en LGPL 3, pyside6-scintilla, trame, VTK, matplotlib, numpy, openpyxl) ne sont pas dans le dépôt. OpenRADIOSS/OpenCourant (AGPL 3) est appelé comme programme séparé ; l'image `simulhub-serveur` le reprend de l'image officielle, dont le code source est public.
