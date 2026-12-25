# Réglages et outils externes

Version 0.1, 2026-12-25, pour SimulHub 8.0.

Ouvrez les réglages par le bouton **Réglages**, en bas à gauche, ou par `Ctrl+,`. Cliquez sur **Enregistrer** pour appliquer vos
changements.

| Onglet | À quoi il sert | À régler |
| --- | --- | --- |
| **Général** | Lecture des dossiers, dossiers créés dans une nouvelle étude | Rarement |
| **Racines** | Dossiers où sont vos études | À l'installation, voir [Installer SimulHub](installation.md#4-déclarer-le-dossier-de-vos-études) |
| **Outils** | Commandes lancées par SimulHub | Seulement pour un programme installé ailleurs |
| **Environnements** | Variables données au solveur, dont le nombre de cœurs | À l'installation |
| **Outils externes** | Installation des programmes depuis un `.zip` | À l'installation, puis pour changer de version |
| **Mises à jour** | Version de SimulHub | Quand une version est annoncée |
| **Préférences** | Thème, langue, confort | À votre goût |

## Préférences utiles

- **Convertir les résultats automatiquement à la fin d'un calcul** évite une question.
- **Langue de l'interface** : français ou anglais, au prochain démarrage.
- **Thème de l'interface** : clair, sombre ou comme Windows.
- **Études travaillant en parallèle** : 2 par défaut. Mettez 1 si vos calculs utilisent déjà tous les cœurs.
- **Lignes gardées dans la sortie** : 5000 par défaut. Le listing complet reste sur le disque.

## Changer la version du solveur

1. Attendez la fin des calculs.
2. Téléchargez la nouvelle archive d'OpenCourant.
3. **Outils externes → OpenRADIOSS → Installer depuis un zip…**.

L'ancien dossier est remplacé **sans copie**. Renommez-le d'abord si vous voulez pouvoir revenir en arrière. Refaites ensuite un calcul
connu, comme la [poutre](premier_calcul.md), avant de reprendre une étude.

## Utiliser un programme installé ailleurs

Dans **Outils**, remplacez la commande. Gardez `{outils}` ou `{disque}` dans les chemins quand c'est possible, surtout sur un disque
externe : la lettre du disque peut changer d'un PC à l'autre.

## Où sont vos réglages

| Fichier, dans le dossier de SimulHub | Contenu |
| --- | --- |
| `hub_config_local.ini` | Racines, commandes et environnements que vous avez modifiés |
| `hub_preferences.json` | Préférences |
| `outils\RadEdit\rad_materiaux.json` | Bibliothèque de matériaux |
| `outils\RadEdit\rad_contacts.json` | Bibliothèque de contacts |

Copiez-les pour les sauvegarder ou les reprendre sur un autre PC. Ne modifiez pas `hub_config.ini` : une mise à jour le
remplace.

## RadEdit Legacy

RadEdit ouvre les fichiers `.rad` en texte, pour ajouter une carte que SimulHub ne propose pas. Ces retouches ne reviennent pas dans le
modèle : la prochaine génération les remplacera, après confirmation. Voir le [README de RadEdit](../../outils/RadEdit/README.md).

## Suite

[Dépannage et limites](depannage.md)
