# OpenRadioss ANIM → VTKHDF

_Version 1.4 (2026-12-24 : temps réel des pas) ; 1.3 (2026-12-22 : titres accentués acceptés, plus de fichier incomplet annoncé comme réussi) ; 1.2 (2026-12-22 : manifeste standard) ; 1.1 (2026-12-17) : installation automatique dans SimulHub (Python embeddable)._

Outil Windows permettant de convertir automatiquement une série de fichiers ANIM OpenRadioss en un fichier VTKHDF unique.

La conversion est réalisée par le convertisseur Python `animtovtkhdf` développé par Kitware.

## 1. Prérequis

- Windows
- Python 3.10 ou supérieur
- WinPython peut être utilisé comme distribution Python portable
- Le convertisseur `openradioss-to-vtkhdf`

La documentation OpenRadioss recommande Python 3.10 ou supérieur.

## 2. Installation

**Dans SimulHub (depuis la version 1.1 de `AnimToVTKHDF.py`, 2026-12-17), rien à faire.**

- `config.bat` trouve tout seul le Python de SimulHub : `SimulHub\python\` (posé par le setup.exe), sinon `SimulHub\WPy64-*\python\` (WinPython), par `_trouver_python.bat`.
- Le convertisseur est lu directement dans `openradioss-to-vtkhdf\src\`, livré avec SimulHub : plus besoin de `pip install`. Ses dépendances (`numpy`, `h5py`) sont dans `requirements.txt`.
- `install.bat` reste utilisable pour installer le convertisseur par pip dans un autre Python ; il ne sert plus dans SimulHub. Si le dossier `openradioss-to-vtkhdf\` manque, l'enveloppe se sert d'un `animtovtkhdf` installé par pip.

## 3. Utilisation

La syntaxe générale est :

```text
AnimToVTKHDF.bat <Dossier_ANIM> <Dossier_sortie> <Fichier_sortie> [options]
```

Exemple :

```bat
AnimToVTKHDF.bat "D:\Calculs\Run001" "D:\Resultats" "Run001.vtkhdf"
```

Le programme recherche automatiquement les fichiers ANIM dans le premier dossier.

Exemple :

```text
D:\Calculs\Run001\
    Run001A001
    Run001A002
    Run001A003
    Run001A004
    ...
```

Tous les fichiers détectés sont triés numériquement et transmis au convertisseur.

## 4. Option -n

L'option `-n` est transmise directement au convertisseur Kitware.

```bat
AnimToVTKHDF.bat "D:\Calculs\Run001" "D:\Resultats" "Run001.vtkhdf" -n
```

Elle correspond à :

```text
-n
--nostatic
```

et signifie :

```text
Do not write cells as static.
```

Cette option est particulièrement importante lorsque le fichier VTKHDF est destiné à une utilisation avec une série temporelle.

## 5. Option -q

L'option `-q` permet de demander au convertisseur de ne pas afficher les détails de conversion :

```bat
AnimToVTKHDF.bat "D:\Calculs\Run001" "D:\Resultats" "Run001.vtkhdf" -q
```

Les deux options peuvent être combinées :

```bat
AnimToVTKHDF.bat "D:\Calculs\Run001" "D:\Resultats" "Run001.vtkhdf" -n -q
```

## 6. Utilisation depuis un autre programme

Le programme peut être appelé depuis n'importe quel logiciel capable d'exécuter une commande Windows.

Exemple :

```text
AnimToVTKHDF.bat "C:\Simulation\Run001" "C:\Results" "Run001.vtkhdf" -n
```

Le code retour peut ensuite être récupéré par le programme appelant.

## 7. Codes retour

### 0 — SUCCESS

Conversion réussie.

Le fichier VTKHDF demandé existe.

### 1 — ERR_ARGUMENTS

Nombre ou format des arguments incorrect.

Syntaxe attendue :

```text
AnimToVTKHDF.bat <Dossier_ANIM> <Dossier_sortie> <Fichier_sortie> [options]
```

### 2 — ERR_ANIM_DIR

Le dossier contenant les fichiers ANIM n'existe pas ou n'est pas un dossier.

### 3 — ERR_OUTPUT_DIR

Le dossier de destination n'existe pas ou n'est pas un dossier.

### 4 — ERR_NO_ANIM

Aucun fichier ANIM n'a été trouvé.

Les fichiers recherchés doivent se terminer par :

```text
Axxx
```

où `xxx` est un nombre à trois chiffres.

Exemples :

```text
A001
A002
A010
```

ou :

```text
CrashA001
CrashA002
CrashA003
```

### 5 — ERR_INVALID_OUTPUT

Le fichier de sortie ne possède pas l'extension `.vtkhdf`.

Exemple invalide :

```text
Run001.vtk
```

Exemple valide :

```text
Run001.vtkhdf
```

### 6 — ERR_INVALID_ANIM_SEQUENCE

Plusieurs séries ANIM différentes ont été détectées ou une incohérence a été trouvée dans les numéros ANIM.

### 10 — CONFIG_NOT_FOUND

Le fichier `config.bat` est introuvable.

### 11 — PYTHON_NOT_FOUND

Aucun Python trouvé : ni `SimulHub\python\python.exe`, ni `SimulHub\WPy64-*\python\python.exe`.

### 20 — ERR_CONVERTER_NOT_INSTALLED

Le convertisseur `animtovtkhdf` ne s'importe pas : dossier `openradioss-to-vtkhdf\src\` absent, ou `numpy` / `h5py` manquants dans le Python de SimulHub (relancer `Installer_dependances.bat`).

### 30 — ERR_CONVERSION

Le convertisseur `animtovtkhdf` a échoué.

Le code retour original du convertisseur est affiché dans la console.

## 8. Exemple d'intégration

Un logiciel externe peut utiliser :

```text
AnimToVTKHDF.bat
    "D:\Simulation\Run001"
    "D:\Results"
    "Run001.vtkhdf"
    -n
```

Puis tester le code retour :

```text
0  → conversion réussie
2  → dossier ANIM invalide
4  → aucun ANIM
20 → convertisseur non installé
30 → erreur de conversion
```

## 9. Convertisseur utilisé

La commande réellement exécutée est équivalente à :

```text
python -m animtovtkhdf [options] [ANIM files ...] output.vtkhdf
```

Options actuellement prises en charge par ce wrapper :

```text
-n / --nostatic
-q / --quiet
```

## 10. Principe

Le `.bat` ne contient aucune logique de conversion.

Il sert uniquement de lanceur :

```text
Programme externe
       │
       ▼
AnimToVTKHDF.bat
       │
       ▼
AnimToVTKHDF.py
       │
       ├── recherche des ANIM
       ├── tri des ANIM
       ├── vérification
       ├── construction de la commande
       │
       ▼
python -m animtovtkhdf
       │
       ▼
fichier .vtkhdf
```

## 11. Temps des pas

Le fichier `.vtkhdf` porte le temps du solveur, dans l'unité du modèle, et non plus le numéro du pas (depuis le 2026-12-24).
Les fichiers convertis avant cette date sont à reconvertir pour en profiter.
Si les temps reculent d'une animation à l'autre, les numéros de pas sont écrits et le journal le signale.
