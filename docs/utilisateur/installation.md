# Installer SimulHub

Version 0.1, 2026-12-25, pour la version qui suivra SimulHub 8.0-pre1.

Ce chapitre installe SimulHub et le solveur sur un PC Windows 64 bits, puis déclare le dossier où vous rangerez vos études.

> **Avec le `setup.exe` de la 8.0-pre1** : il ne propose pas encore OpenCourant et ne contient ni les études de démonstration
> ni les bibliothèques de départ. Installez le solveur [depuis une archive](#2-installer-le-solveur). Pour les démonstrations, voir
> [Premier calcul](premier_calcul.md#avant-de-commencer).

## 1. Lancer l'assistant

1. Téléchargez `SimulHub-<version>-setup.exe` depuis la page des [versions publiées](https://github.com/Louisu127/simulhub/releases).
2. Lancez-le. Il ne demande pas de droits administrateur. Windows peut afficher un avertissement pour un programme téléchargé.
3. Choisissez le dossier. Par défaut, c'est `Documents\SimulHub` ; un disque externe convient aussi.
4. Cochez **Télécharger et installer le solveur OpenCourant**. La case est décochée par défaut.
5. Laissez l'assistant terminer. Il télécharge les composants Python, puis le solveur (350 Mo, 1 Go sur le disque).

Il faut une connexion Internet pendant toute l'installation, qui prend plusieurs minutes.

| Si l'assistant signale… | Que faire |
| --- | --- |
| L'échec des paquets Python | Vérifiez la connexion, puis lancez `Installer_dependances.bat` dans le dossier de SimulHub |
| L'échec d'OpenCourant | SimulHub s'ouvre quand même. Installez le solveur à l'étape suivante |

## 2. Installer le solveur

Passez cette étape si l'assistant a déjà installé OpenCourant.

1. Téléchargez `OpenCourant_win64.zip` depuis la page des [versions d'OpenCourant](https://github.com/OpenCourant/OpenCourant/releases).
   Ne décompressez pas l'archive.
2. Dans SimulHub, ouvrez **Réglages**, en bas à gauche, puis l'onglet **Outils externes**.
3. Sur la ligne **OpenRADIOSS**, cliquez sur **Installer depuis un zip…** et choisissez l'archive.

La ligne doit passer de « Absent » à « Installé ». Le nom OpenRADIOSS est conservé : OpenCourant en est la suite.

**Attention :** si un programme est déjà installé, son dossier est remplacé sans copie.

## 3. Installer Notepad++

SimulHub ouvre les listings du solveur dans Notepad++. S'il est absent, un message « Ouverture impossible » s'affiche à la fin du
Starter et du moteur, même quand le calcul a réussi.

Téléchargez la version portable au format `.zip` depuis le [site de Notepad++](https://notepad-plus-plus.org/downloads/), puis
installez-la de la même façon, sur la ligne **Notepad++**.

Les autres lignes sont facultatives :

| Programme | Utile pour |
| --- | --- |
| ParaView | Ouvrir les résultats 3D ailleurs que dans la page Vue 3D |
| PrePoMax | Les calculs CalculiX |
| Tableur | Ouvrir les fichiers de courbes dans un tableur |

## 4. Déclarer le dossier de vos études

Une **racine** est un dossier qui contient vos études. SimulHub y lit deux niveaux :

```text
Simulations\            la racine
    Support moteur\     un projet
        Choc avant\     une étude
```

1. Créez ce dossier dans l'explorateur Windows, par exemple `D:\Simulations`. SimulHub ne le crée pas.
2. Dans **Réglages → Racines**, remplacez la valeur de **Racine 1** par ce chemin.
3. Cliquez sur **Enregistrer**.

La valeur d'origine, `{disque}\Documents\Simulations`, part de la racine du disque où se trouve SimulHub. Ce n'est pas votre
dossier Documents. Si SimulHub est sur un disque externe, gardez `{disque}` à la place de la lettre : le chemin restera bon sur un autre PC.

**Vérifiez que Racine 1 existe.** SimulHub crée les nouveaux projets dans la première racine qu'il trouve. Si Racine 1 est
introuvable, vos projets iront dans la **Racine 2**, le dossier `exemples` de SimulHub. La page **Journal** signale les racines introuvables.

Un dossier dont le nom commence par `_` est ignoré. C'est pratique pour ranger des archives.

## 5. Régler le nombre de cœurs

Dans **Réglages → Environnements**, `OMP_NUM_THREADS` fixe le nombre de cœurs utilisés par le moteur. La valeur livrée est 12.
Mettez le nombre de cœurs **physiques** de votre PC : au-delà, le calcul ralentit en général.

## 6. Vérifier l'installation

Dans la page **Études**, cliquez sur le projet **Demonstrations**. Ses études doivent apparaître dans la deuxième colonne. Vous pouvez
passer au [premier calcul](premier_calcul.md), qui vérifie toute la chaîne.

## Mettre à jour

1. Ouvrez **Réglages → Mises à jour**.
2. Cliquez sur **Rechercher une mise à jour**, puis sur **Télécharger et installer**.

SimulHub se ferme, se met à jour et redémarre. Vos études, vos réglages et les outils externes ne sont pas touchés. Le dossier
`exemples` non plus : les nouvelles démonstrations n'arrivent donc pas par ce chemin. L'ancienne version reste disponible par
**Revenir à la version précédente**.

Gardez le canal **Stable**. Le canal **Développement** suit chaque modification, sans attendre une version publiée.

## Installer sans l'assistant

1. Téléchargez le [dépôt](https://github.com/Louisu127/simulhub) et décompressez-le.
2. Placez une distribution WinPython 64 bits, avec Python 3.13, dans ce dossier. Son nom doit commencer par `WPy64-`.
3. Lancez `Installer_dependances.bat`, puis `Lancer_SimulHub.bat`.
4. Pour les démonstrations, importez les matériaux et les contacts comme l'indique la page [Bibliothèques](../../bibliotheques/README.md).
