# Exploiter les résultats

Version 0.1, 2026-12-25, pour SimulHub 8.0.

## 1. Contrôler avant d'interpréter

Quelques minutes suffisent pour écarter les erreurs les plus fréquentes.

1. **Regardez la déformée** à l'échelle 1. Les appuis tiennent-ils ? Les pièces se traversent-elles ?
2. **Regardez les énergies** dans les courbes. L'énergie de *hourglass* doit rester petite devant l'énergie interne. Dix pour cent est
   une limite courante.
3. **Comparez un chiffre** à un calcul à la main : réaction totale, flèche, énergie du choc.
4. **Changez la taille de maille** et relancez. Un résultat qui bouge beaucoup n'est pas encore fiable.

## 2. La vue 3D

Ouvrez la page **Vue 3D** et cliquez sur le `.vtkhdf` dans la barre du haut.

![Contrainte de von Mises dans la vue 3D](images/resultats_vue3d.png)

- **Champ** et **Composante** choisissent la grandeur. La contrainte s'ouvre sur von Mises.
- **Déformée x** amplifie les déplacements. Remettez 1 avant de conclure sur un contact.
- Le curseur du bas choisit l'instant. **Lire** anime le calcul.
- À gauche, décochez une pièce pour la cacher. Un clic droit permet de l'isoler.
- **Coupe** montre l'intérieur d'une pièce.

**Comparer deux instants ou deux calculs** : cochez **Échelle figée** et gardez les mêmes bornes. Sinon, les couleurs changent
de sens d'une image à l'autre.

**Lire une valeur** : enfoncez **Sonde au clic**, puis cliquez sur le modèle. **Courbe de la sonde** trace cette valeur dans le
temps.

**Trouver le maximum** : **Repérer le min et le max** cherche dans tout le volume, pas seulement sur la peau visible.

Une contrainte est donnée au point d'intégration de l'élément, donc sous la surface. En flexion, la valeur en peau est plus
élevée. À l'inverse, la contrainte dans un angle vif ou au bord d'un blocage monte sans fin quand on affine le maillage. Elle ne se
compare pas à une limite d'élasticité.

## 3. Les courbes

Ouvrez la page **Courbes** et cliquez sur le `.csv` dans la barre du haut.

1. Sous le graphe, ouvrez l'onglet **Courbes** et cliquez sur **Ajouter une courbe**.
2. Cliquez dans la colonne **Définition** : le temps en X, la grandeur voulue en Y.
3. Cliquez dans la colonne **Traitement** pour dériver, filtrer ou changer d'unité.

![Réaction d'un mur, dérivée puis filtrée](images/resultats_courbes.png)

### Lire une force

**Les forces de contact et de réaction doivent être dérivées.** Le solveur enregistre leur impulsion, en N·s, pour les colonnes `FNX`,
`FNY`, `FNZ`, `REACX`, `REACY` et `REACZ`. Dans **Traitement**, choisissez l'opération **dérivée par rapport à X**. Vous obtenez des newtons.

### Filtrer un choc

Une force ou une accélération de choc est souvent bruitée. Le **filtre CFC** suit la norme SAE J211. Une classe CFC 1000 coupe vers
1 650 Hz. Un filtre trop bas efface aussi une partie du pic : comparez toujours avec la courbe non filtrée, et indiquez la classe sur vos
graphes.

### Combiner des courbes

- **Courbe calculée…** additionne ou compare deux courbes. La **courbe croisée** trace l'une en fonction de l'autre, par exemple la force
  en fonction du déplacement.
- **Spectre (FFT)…** montre les fréquences.
- Un fichier d'essai `.csv` ou `.xlsx` s'ajoute dans l'onglet **Sources**, pour comparer mesure et calcul.

### Garder et réutiliser un tracé

**Enregistrer** crée un fichier `.courbes.json`. Il garde la mise en forme et le chemin des fichiers, pas les données. Après un
nouveau calcul, **Recharger** met les courbes à jour. **Export autonome…** inclut les données, pour envoyer le tracé ou
l'archiver.

## 4. Pour un rapport

| Besoin | Où |
| --- | --- |
| Image 3D | Vue 3D, onglet **Export**, **Capture PNG…** |
| Vidéo | Vue 3D, onglet **Export**, **Vidéo MP4…** |
| Image d'un graphe | Courbes, onglet **Export**, **Image…**, avec la taille en cm et la résolution |
| Valeurs | Courbes, onglet **Export**, **CSV…** |

Les captures, les vidéos et les CSV ne remplacent jamais un fichier existant : choisissez un nouveau nom.

Quand l'exploitation est terminée, passez la phase **Exploitation des résultats** à **Fait**.

## Suite

[Dépannage et limites](depannage.md)
