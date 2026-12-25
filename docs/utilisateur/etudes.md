# Organiser ses études

Version 0.1, 2026-12-25, pour SimulHub 8.0.

La page **Études** montre vos projets, leurs études et l'avancement de chacune. Tout ce qu'elle affiche est lu sur le disque :
SimulHub n'a pas de base de données cachée.

## Projets et études

Un projet est un dossier placé directement dans une racine. Une étude est un dossier placé dans un projet. Pour déclarer une racine, voir
[Installer SimulHub](installation.md#4-déclarer-le-dossier-de-vos-études).

1. **Créer un projet** : bouton à droite du titre **Projets**. Le projet est créé dans Racine 1.
2. **Créer une étude** : choisissez le projet, puis cliquez sur **Étude**. SimulHub crée quatre dossiers.
3. **Ajouter la géométrie** : dans l'en-tête de l'étude, cliquez sur le bouton d'import, choisissez le fichier, puis le dossier `geometrie`.

| Dossier | Contenu |
| --- | --- |
| `geometrie` | La CAO |
| `modele` | Le modèle SimulHub, les fichiers `.rad`, et ce que le solveur écrit à côté |
| `calcul` | Libre. SimulHub reconnaît les fichiers à leur nom, quel que soit leur dossier |
| `resultats` | Les résultats convertis et vos tracés |

L'import copie le fichier et ne remplace jamais un fichier existant. Vous pouvez aussi copier vos fichiers avec l'explorateur
Windows. SimulHub relit le disque tout seul ; `F5` force la lecture.

Pour renommer ou supprimer une étude, passez par l'explorateur Windows, quand aucun calcul n'y tourne.

## Retrouver une étude

Chaque colonne a son filtre. Celui de **Projets** cherche aussi dans les noms des études. Les études se trient par date, par nom ou
par état. La petite barre à droite d'une étude montre ses phases déjà faites.

## Suivre l'avancement

La carte **Pipeline** montre les phases, de la géométrie à l'exploitation. Cliquez sur une phase pour voir ce qu'elle lit et ce
qu'elle produit.

| Statut | Sens |
| --- | --- |
| **À faire** | Rien n'est déclaré |
| **En cours** | Vous y travaillez |
| **Fait** | Posé par SimulHub quand un programme se termine bien, ou par vous |
| **À refaire** | Une donnée a changé. Un commentaire vous est demandé |

Le statut est une déclaration. SimulHub ne sait pas si un résultat est juste. Pour changer un statut, cliquez dessus.

Après une modification du modèle, ouvrez la phase modifiée et cliquez sur le bouton qui marque **à refaire** les phases suivantes. La
liste est montrée avant tout changement.

## Garder une trace

- Un **commentaire** se rattache à une phase. Exemple : « maille de 2 mm au rayon ».
- Une **note** concerne toute l'étude. Exemple : une hypothèse de chargement.

Statuts, commentaires et notes sont dans le dossier `_simulhub` de l'étude. Ils suivent l'étude si vous la copiez ailleurs.

## Archiver et transmettre

Ces actions sont dans l'en-tête de l'étude, ou dans son menu **⋯**.

- **Exporter** crée un `.zip` de toute l'étude et ne supprime rien. SimulHub peut laisser de côté les fichiers bruts déjà
  convertis, souvent les plus lourds.
- **Archiver puis supprimer les bruts déjà convertis…** libère de la place. Les fichiers ne sont supprimés qu'après relecture de
  l'archive, qui reste dans l'étude.
- **Restaurer une archive…** remet ces fichiers en place, sans jamais remplacer un fichier existant.

## Suite

[Géométrie et maillage](maillage.md)
