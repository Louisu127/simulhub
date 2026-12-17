# RadEdit — État des versions

**Version de ce fichier : v1.12 (mis à jour le 2026-12-17 : réglages personnels dans rad_config_local.ini ; v1.11 : interface en anglais, 0.24 ; v1.10 : socle de traduction de l'interface ; v1.9 : documentation en anglais)**
Source : v1.7 du 2026-11-16, plus la livraison 0.23 (RadEdit web pour la version serveur de SimulHub).
Ce fichier est la référence des versions par fichier.

## État courant

Version globale : **v0.24** : interface écrite en anglais (0.23 : RadEdit web ajouté).

### v0.25 en cours — réglages personnels séparés (2026-12-17)

Chantier « installation et mises à jour » de SimulHub (lot 0) : `rad_config.ini` était à la fois livré et modifié par la boîte de préférences, donc impossible à remplacer par une mise à jour sans perdre les préférences.

- **`rad_config.ini` 0.14** (le fichier disait 0.12, ce tableau 0.13) : `[general] fichier_local = rad_config_local.ini`.
- **`rad_config.py` 0.13 (N6)** : le livré, puis le fichier local clé par clé ; section inconnue du livré ignorée et signalée (`Reglages.avertissements`) ; `[general] version` lu dans le livré seulement ; `charger(..., chemin_local=...)` pour vérifier un local candidat.
- **`rad_reglages.py` 0.2 (R7)** : la boîte de préférences n'écrit plus que les écarts au livré, dans le local ; vérification du couple avant écriture. Sans `fichier_local`, ancien fonctionnement.
- `test_rad_config_local.py` 0.1 (nouveau). Pas de migration automatique : un réglage fait à la main dans l'ancien `rad_config.ini` (chemin de `cfg_radioss` par exemple) est à recopier dans `rad_config_local.ini` ; les préférences d'affichage se refont dans la boîte.
- Suite chez Claude, sous Linux, avec PySide6 6.11 et pyside6-scintilla 5.6.3.7 : **735 passés, 3 ignorés** (728 + 7 nouveaux). **Pas vérifié sous Windows.**

### v0.24 — interface en anglais (2026-12-16)

Décision de Louis (2026-12-16) : RadEdit passe « Legacy », son cœur sera partagé avec SimulHub ; pas de traduction multiple, l'interface passe directement en anglais. Les modules de cœur gardent leurs messages en français jusqu'au partage.

- **`rad_gui.py` 0.19 (G20)**, **`rad_gui_contacts.py` 0.4**, **`rad_web.py` 0.2** : menus, boutons, boîtes de dialogue, bulles d'aide et messages en anglais. Les valeurs enregistrées ne changent pas (« nom (importé) », clés, mots-clés RADIOSS).
- **Retirés** : `rad_langue.py`, `test_rad_langue.py`, `langues/` (copie du module de langue de SimulHub et catalogue vide, plus utiles).
- **`README.md` 0.24** et **`README.en.md` 1.1** : paragraphe « Interface en anglais » ; le README cite encore les anciens libellés français.
- Tests : `test_rad_gui.py` 0.16, `test_rad_gui_contacts.py` 0.4, `test_rad_gui_echange.py` 0.2, `test_rad_gui_series.py` 0.2 (textes attendus en anglais). Suite chez Claude, sous Linux, avec PySide6 6.11 et pyside6-scintilla 5.6.3.7 (versions figées de `Installer_dependances.bat`) : **728 passés, 3 ignorés** (731 avant, moins les 3 tests de `test_rad_langue.py` retirés).


### v0.23 — RadEdit web (2026-12-14, livré avec SimulHub 7.2)

Décision de Louis : sur le serveur, RadEdit est une appli web séparée et autonome (port 7072 derrière le proxy), qui garde le cœur sans Qt. Premier pas : l'éditeur seul.

- **Nouveau `rad_session.py` 0.1 (H1–H4)** : chemin vérifié sous la racine des études, sommaire des mots-clés, session d'édition avec empreinte SHA-256 du fichier ouvert, enregistrement par `rad_fichier` (F4, F6 : copie dans `_radedit/`, fins de ligne gardées) refusé si le fichier a changé sur le disque entre-temps, sauf choix explicite.
- **Nouveau `rad_web.py` 0.1 (H5–H7)** : appli trame, éditeur Monaco, sommaire cliquable, boîtes « conflit » et « modifications non enregistrées ». Ouvert par SimulHub avec `?fichier=`.
- **Nouveau `test_rad_session.py` 0.1** (11 tests).
- Vérifié : deck de 150 000 lignes (8,8 Mo) ouvert en 1,4 s, enregistré en 1,3 s ; CRLF conservé.
- Pas encore dans RadEdit web : insertion de cartes, bibliothèques de matériaux et de contacts. Un seul deck à la fois, un seul utilisateur.
- Suite chez Claude, sous Linux : **575 passés, 6 ignorés** (environnement différent de la machine de Louis, d'où l'écart avec le décompte attendu de la 0.22).

### Rappel de la v0.22

La bibliothèque de matériaux s'importe et s'exporte, sur le modèle des recettes de contact (0.18). La bibliothèque de matériaux s'importe et s'exporte, sur le modèle des recettes de contact (0.18).

Choix validés par Louis le 2026-11-16 :
- format d'échange : celui de `rad_materiaux.json` (format 4), décrit dans `rad_materiaux_format.md` ;
- nom déjà pris : le matériau importé devient « nom (importé) ». Le remplacement d'un existant est un choix explicite, ligne par ligne ;
- export : les matériaux cochés. L'écriture sur `rad_materiaux.json` est refusée (M1 réécrit, comme K1) ;
- import : va dans la liste de l'éditeur. Rien n'est écrit avant « Enregistrer », et le fichier importé n'est jamais modifié (M11) ;
- unités : une valeur d'unité inconnue ou de dimension fausse est retirée et signalée, jamais réinterprétée (M3) ;
- éléments inconnus du schéma local : conservés tels quels (M6).

Écart à la proposition : M3 s'applique désormais aussi aux **cellules des séries** au chargement, et pas seulement à la composition. Sans cela, une unité fausse arrivée par import n'aurait été vue qu'au moment d'insérer. Le terme reste à sa place, seule la cellule part (M9). Les unités des axes de courbes ne sont toujours contrôlées qu'à l'insertion.

### Rappel de la v0.21 (même jour)

LAW70, LAW62, /VISC/PRONY et /VISC/LPRONY, séries de termes, /FUNCT de la bibliothèque à partir de 7001. Formats relevés dans les `.cfg` fournis par Louis : `matl70_foam_tab.cfg` (radioss2019), `matl62_visc_hyp.cfg` (radioss2022), `mat_VISC_PRONY.cfg` (radioss2021), `mat_VISC_LPRONY.cfg` (radioss2023).

Choix validés : courbes de LAW70 stockées dans la bibliothèque (faisceaux, Fscale vide) ; LAW62 pour les types mousse et élastomère ; import Excel par le collage (vitesse, ε, σ) ; saisie de τi, écriture de βi = 1/τi ; /VISC/PRONY limitée à Itab = 0 ; /VISC interdite sur LAW42 et LAW62 ; `premier_id = 7001` placé dans `rad_materiaux_lois.toml` (`[fonction]`) et non dans `rad_config.ini`, à déplacer si Louis le préfère. Les points ouverts sont repris plus bas.

## Versions par fichier

| fichier | version |
|---|---|
| `rad_session.py` | **0.1** (nouveau, web) |
| `rad_web.py` | **0.2** (textes en anglais) |
| `test_rad_session.py` | **0.1** (nouveau) |
| `rad_gui.py` | **0.19** (G20 : interface écrite en anglais) |
| `rad_gui_contacts.py` | **0.4** (textes en anglais) |
| `rad_contacts.py` | 0.3 |
| `rad_contacts.json` | format 1 (inchangé) |
| `rad_contacts_format.md` | 1.0 (`RadEdit/rad_contacts_format.md` dans le projet) |
| `rad_installation.py` | 0.1 (`claude/rad_installation.py` dans le projet) |
| `rad_insertion.py` | 0.3 |
| `rad_config.py` | **0.13** (N6 : fichier local) |
| `rad_config.ini` | **0.14** (fichier_local) |
| `rad_cartes.py` | 0.5 |
| `rad_materiaux.py` | **0.6** (M1 réécrit, M11 : `exporter`, `lire_echange`, `planifier_import`, `appliquer_import`, `nom_importe`, `est_la_bibliotheque` ; lecture et écriture factorisées ; M3 étendu aux séries) |
| `rad_materiaux_format.md` | **1.0** (nouveau ; `RadEdit/rad_materiaux_format.md` dans le projet) |
| `rad_materiaux_lois.toml` | 0.6 |
| `rad_materiaux.json` | format 4 (inchangé) ; formats 1 à 3 toujours lus |
| `rad_unites.py` | 0.1 |
| `rad_deck.py` | 0.1 |
| `rad_fichier.py` | 0.3 |
| `rad_favoris.py` | 0.1 |
| `rad_reglages.py` | **0.2** (R7 : écriture dans le fichier local) |
| `test_rad_config_local.py` | **0.1** (nouveau) |
| `rad_rapport.py` | 0.2 |
| `README.md` | **0.24** (interface en anglais) |
| `rad_langue.py`, `test_rad_langue.py`, `langues/` | **retirés en 0.24** (interface écrite en anglais) |
| `README.en.md` | **1.1** (traduction de `README.md` 0.24, contrôlée par `tests/test_hub_traductions.py` de SimulHub) |
| `rad_materiaux_format.en.md` | **1.0** (nouveau : traduction de `rad_materiaux_format.md` 1.0) |
| `rad_contacts_format.en.md` | **1.0** (nouveau : traduction de `rad_contacts_format.md` 1.0) |
| `test_rad_installation.py` | 0.1 (`claude/test_rad_installation.py` dans le projet) |
| `test_rad_contacts.py` | 0.3 |
| `test_rad_gui_contacts.py` | **0.4** |
| `test_rad_gui.py` | **0.16** |
| `test_rad_gui_series.py` | **0.2** |
| `test_rad_gui_echange.py` | **0.2** |
| `test_rad_materiaux.py` | **0.7** (25 tests de plus : export, lecture d'échange, unités, plan et fusion d'import, exemple du document de format) |
| `test_rad_insertion.py` | 0.3 |
| `test_rad_config.py` | 0.12 |
| `test_rad_cartes.py` | 0.5 |
| `test_rad_unites.py` | 0.1 |
| `_trouver_python.bat` | 0.7 |
| `Installer_dependances.bat` | 0.7 |
| `Lancer_RadEdit.bat` | 0.7 |
| `Lancer_tests.bat` | 0.7 |
| `pytest.ini` | 0.1 |

Données (hors code) : `RadEdit/recettes/contacts_balistique_erosion.json` 1.0.

**719 tests attendus** : 717 exécutés + 2 ignorés. C'est 682 (v0.21) + 25 (`test_rad_materiaux.py`) + 12 (`test_rad_gui_echange.py`).

**Vérification faite ici** :
- 202 tests passent + 2 ignorés : `test_rad_materiaux.py`, `test_rad_gui_series.py` et `test_rad_gui_echange.py`. L'interface a tourné en mode sans écran ; Scintilla et les modules absents de l'environnement étaient remplacés par des bouchons.
- L'exemple complet de `rad_materiaux_format.md` est relu par un test : le document ne peut pas dériver du code sans qu'un test échoue.

`test_rad_gui.py` n'a pas pu être exécuté ici (il exige la vraie fenêtre). Il n'a pas changé ; les boutons ajoutés à l'éditeur ne modifient rien de ce qu'il vérifie, à confirmer par `Lancer_tests.bat`.

## Invariants en vigueur

Par module (l'en-tête de chaque module fait foi) :
- `rad_cartes` : C1–C11 ;
- `rad_deck` : D1–D6 ;
- `rad_session` : H1–H4 ; `rad_web` : H5–H7 (RadEdit web, 0.23) ;
- `rad_fichier` : F1–F6 ;
- `rad_insertion` : S1–S7 ;
- `rad_unites` : U1–U5 ;
- `rad_materiaux` : **M1–M11** (M1 réécrit, M3 étendu aux séries, M11 nouveau) ;
- `rad_contacts` : K1–K11 ;
- `rad_favoris` : V1–V5 ;
- `rad_reglages` : R1–R6 ;
- `rad_config` : N1–N5 ;
- `rad_gui` : **G1–G19** (G19 nouveau) ;
- `rad_gui_contacts` : E1–E12 ;
- `rad_rapport` : P1–P3 ;
- `rad_installation` : B1–B5.

Les préfixes R, G, M et E existent aussi dans SimulHub avec un autre sens. Les deux outils sont séparés : pas de collision dans le code, mais à savoir en lisant.

## Points ouverts

- Import : les unités des axes de courbes et de faisceaux ne sont contrôlées qu'à l'insertion, pas à la lecture.
- Import et export ne sont testés que par appels (offscreen) : les boîtes elles-mêmes restent à essayer à la main une fois.

- **À vérifier au premier lancement des tests** : la famille sous laquelle `data_hierarchy.cfg` range /VISC/PRONY et /VISC/LPRONY. Le schéma dit `VISC`. Si l'index les range ailleurs, RadEdit les retrouve par alias seul (`_carte`). Si l'alias lui-même diffère (`USER_NAMES`), le test « catalogue réel » échoue en nommant la carte : corriger `alias` dans le `.toml`.
- **À vérifier avant le premier calcul** :
  - convention de signe des courbes LAW70 ;
  - comportement du starter avec des nu_i vides dans LAW62 ;
  - dimension de `mu_max` de LAW62 (« eddyviscosity » dans le `.cfg`) ;
  - lois qui acceptent Form = 1 de /VISC/LPRONY.
- Non pris en charge : courbe de traction de LAW70 (Itens = 1), Itab = 1 ou 2 de /VISC/PRONY.
- Le préfixe B n'est pas encore dans la liste des instructions du projet (« RadEdit — C, D, F, S, U, M, K, V, R, N, G, E, P ») : à ajouter par Louis.
- Une ligne d'interface décochée dans une recette n'est pas écrite du tout. Décision du 2026-10-27 : la recette est supposée bien conçue.
- Réutilisation des surfaces existantes du deck à l'insertion : reportée.
