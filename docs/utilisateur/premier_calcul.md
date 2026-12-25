# Premier calcul : la poutre

Version 0.3, 2026-12-25, pour SimulHub 8.0.

Ce chapitre mène de la géométrie aux courbes sur une étude livrée avec SimulHub. Le modèle est déjà
prêt : vous le maillez, vous lancez le calcul et vous comparez la flèche à la théorie.

**Le cas.** Une poutre en acier de 200 × 20 × 10 mm est encastrée à un bout. Une force de 200 N vers
le bas est appliquée à l'autre bout. La théorie des poutres donne une flèche de **1,52 mm**.

Unités de toute l'étude : mm, s, N, MPa, Mg (tonne).

## Avant de commencer

- SimulHub et Notepad++ sont installés, voir [Installer SimulHub](installation.md).
- Le solveur OpenCourant est dans `outils\OpenRADIOSS`. SimulHub y lit aussi la description des cartes : sans lui,
  la génération des fichiers de calcul est refusée.
- Le projet **Demonstrations** apparaît dans la page **Études**.

Si le projet n'apparaît pas, vous avez sans doute mis à jour une version plus ancienne : la mise à jour intégrée ne modifie jamais
le dossier `exemples`. Relancez l'assistant d'installation dans le même dossier, il ajoute les fichiers absents.

## 1. Ouvrir l'étude

1. Dans la page **Études**, cliquez sur le projet **Demonstrations**, puis sur l'étude **Poutre en flexion** dans la deuxième colonne.
2. Dans le bandeau sombre à gauche, cliquez sur **Modèle**.
3. Dans la barre du haut, cliquez sur **poutre.step**.

![Page Études, poutre sélectionnée](images/poutre_etude.png)

À droite, la carte **Pipeline** montre les phases du calcul. Ici, seule la ligne du bas sert, de la géométrie à l'exploitation
des résultats. La ligne du haut concerne CalculiX.

La poutre s'affiche en 3D. SimulHub retrouve seul le modèle enregistré à côté, `poutre.shm`.

## 2. Regarder le modèle

Quatre onglets, à gauche de la vue 3D, suivent l'ordre du travail. Cliquez sur une ligne pour voir sa fiche à droite.

| Onglet | Ce qu'il contient ici |
| --- | --- |
| **Géométrie** | La pièce et trois sélections nommées : Encastrement, Extremite, Point de mesure |
| **Maillage** | La taille des éléments (2,5 mm) et une extrusion de 80 couches sur la longueur |
| **Modèle** | Le matériau (S235, élastique) et l'encastrement |
| **Calcul** | La durée (0,02 s), la force en bout et le déplacement à enregistrer |

La force et l'encastrement visent des sélections nommées, pas des nœuds. Vous pouvez donc remailler sans les refaire.

## 3. Mailler

Cliquez sur **Mailler**. La ligne sous la vue indique le résultat : 4 617 nœuds et 3 520 éléments C3D8, des hexaèdres
à 8 nœuds. Ces nombres peuvent varier un peu d'une version de Gmsh à l'autre.

![Poutre maillée](images/poutre_maillage.png)

## 4. Générer les fichiers de calcul

1. Ouvrez l'onglet **Calcul**, puis la ligne **Vérifier et générer**.
2. Lisez le résultat du contrôle, à droite. Il doit indiquer « Contrôles préliminaires réussis ».
3. Cliquez sur **Générer les deux .rad**.

![Contrôle et génération](images/poutre_generation.png)

SimulHub écrit `poutre_0000.rad`, lu par le Starter, et `poutre_0001.rad`, lu par le moteur (Engine).

**Si la génération est bloquée**, chaque point à corriger est listé. Cliquez dessus pour ouvrir la fiche concernée. Si
le matériau S235 manque à votre bibliothèque, ouvrez **Bibliothèques → Matériaux… → Importer…**, choisissez
`bibliotheques\materiaux_demonstration.json`, puis cliquez sur **Enregistrer**.

## 5. Lancer le Starter

Le Starter vérifie le modèle et prépare le calcul.

1. Revenez à la page **Études** et cliquez sur la phase **Starter** de la carte.
2. Cliquez sur **Lancer Starter OpenRADIOSS**.
3. À la fin, SimulHub ouvre le listing `poutre_0000.out` dans Notepad++. Vérifiez qu'il ne signale aucune erreur.

![Phase Starter](images/poutre_starter.png)

Le bouton **Diagnostic solveur**, à côté de « Ce qu'elle produit », résume les erreurs et les avertissements du listing.
Une phase réussie passe à **Fait** : cela signifie que le programme s'est terminé normalement, pas que le résultat est juste.

## 6. Lancer le moteur

1. Cliquez sur la phase **Moteur**, puis sur **Lancer Moteur OpenRADIOSS**.
2. Suivez l'avancement dans la page **Calculs**. Il faut environ 110 000 cycles (estimation) ; la durée dépend du poste.
3. À la fin, SimulHub propose de convertir les résultats. Acceptez.

Les conversions produisent un fichier `.vtkhdf` pour la vue 3D et un fichier `.csv` pour les courbes, rangés dans `resultats`. Si vous avez refusé,
lancez-les plus tard depuis **Conversion des animations** et **Conversion des courbes**.

## 7. Lire la flèche

1. Ouvrez la page **Courbes** et cliquez sur le fichier `.csv` dans la barre du haut.
2. Sous le graphe, ouvrez l'onglet **Courbes** et cliquez sur **Ajouter une courbe**.
3. Cliquez dans la colonne **Définition** de la nouvelle ligne. Gardez le temps en **Colonne X** et choisissez en **Colonne Y**
   la colonne **DZ** du point de mesure.

La force monte pendant 9,6 ms, puis reste constante. Lisez la courbe sur ce palier : elle doit rester proche de **−1,52 mm**,
avec une petite ondulation. Le signe est négatif parce que la poutre descend.

Un écart de quelques pour cent peut venir de la formulation des éléments. Au-delà de 5 %, quelque chose est à vérifier.

## 8. Voir les contraintes

1. Ouvrez la page **Vue 3D** et cliquez sur le fichier `.vtkhdf` dans la barre du haut.
2. Dans **Champ**, choisissez la contrainte de von Mises.
3. Placez le curseur du bas sur le dernier pas.
4. Pour mieux voir la flexion, augmentez **Déformée x**, par exemple à 20.

Près de l'encastrement, attendez-vous à environ 90 à 95 MPa, alors que la théorie donne 120 MPa en surface.
L'écart est normal : l'élément donne la contrainte en son centre, sous la surface. La valeur exacte dans l'angle encastré
n'a pas de sens, car elle augmente sans fin quand on affine le maillage.

## Pour aller plus loin

- Doublez la force dans l'onglet **Calcul** : la flèche doit doubler. Donnez d'abord un autre **Nom du calcul** dans
  **Durée et sorties**, pour garder les premiers résultats.
- Pour partir de votre propre CAO, continuez avec [Organiser ses études](etudes.md).
- Essayez les autres [études de démonstration](../demonstrations.md) : contact, plasticité, caoutchouc, articulation, rupture et
  écrasement.
