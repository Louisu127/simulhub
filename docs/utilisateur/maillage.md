# Géométrie et maillage

Version 0.1, 2026-12-25, pour SimulHub 8.0.

Ce chapitre part d'une CAO et donne un maillage prêt à recevoir matériaux et conditions. Les exemples viennent de l'étude
**Bille sur plaque**, dans le projet **Demonstrations**.

## 1. Ouvrir la CAO

Choisissez l'étude, ouvrez la page **Modèle** et cliquez sur le fichier CAO dans la barre du haut. Les formats lus sont STEP, IGES et
BREP. Les longueurs sont en **millimètres**.

**Préparez la CAO avant** : SimulHub ne la modifie pas.

- Des pièces qui se chevauchent sont signalées. Corrigez-les dans votre logiciel de CAO.
- Une pièce à raffiner à un endroit précis gagne à avoir une face découpée à cet endroit.
- Le mailleur ne produit que des **éléments de volume**. Les coques et les poutres ne sont pas disponibles.

**Enregistrer le modèle** (`Ctrl+S`) crée un fichier `.shm` dans le dossier `modele`. Il contient tous vos réglages, mais pas le
maillage : il faut remailler après une réouverture.

## 2. Se déplacer et choisir

| Geste | Effet |
| --- | --- |
| Glisser | Tourner la vue |
| Clic | Choisir ce qui est sous la souris |
| `Ctrl` + clic | Ajouter au choix ou en retirer |
| `Échap`, ou clic dans le vide | Vider le choix |
| `F` / `Maj+F` | Cadrer le choix / tout le modèle |
| `F2` / `Suppr` | Renommer / supprimer la ligne choisie |

La ligne **Choisir** décide de ce que prend le clic : faces, points, pièces, nœuds ou éléments. Les deux derniers demandent un maillage à
jour. **Masquer**, **Isoler** et la coupe aident à atteindre une face cachée. Un clic droit propose les actions possibles.

## 3. Nommer les sélections

Une **sélection nommée** désigne l'endroit où s'appliquera un blocage, une force ou un raffinement.

1. Choisissez une ou plusieurs faces dans la vue.
2. Dans l'onglet **Géométrie**, cliquez sur **Nommer le choix…**.
3. Donnez un nom parlant, par exemple « Encastrement ».

La sélection retient la géométrie, pas les nœuds : elle reste valable quand vous remaillez. Si la CAO change, SimulHub cherche à
retrouver les faces. Celles qu'il ne reconnaît pas sont signalées **À réparer**. Vérifiez vos sélections après chaque
modification de la CAO.

Une sélection de nœuds ou d'éléments dépend du maillage : elle est à refaire après un remaillage.

## 4. Régler la taille des éléments

Dans l'onglet **Maillage**, cliquez sur une pièce. Chaque pièce a ses propres valeurs.

| Réglage | Rôle |
| --- | --- |
| **Taille** | Taille visée des éléments |
| **Taille mini** | Limite basse, pour les petits détails et les courbures |
| **Ordre** | Linéaire ou quadratique |
| **Courbures** | Nombre d'éléments pour faire un tour complet sur une surface courbe |

**La plus petite maille décide de la durée du calcul.** En explicite, le pas de temps suit la plus petite arête. Diviser la taille par
deux dans toute la pièce donne environ 8 fois plus d'éléments et 2 fois plus de cycles, donc un calcul environ 16 fois plus long.

### Raffiner une zone

1. Nommez les faces à raffiner.
2. Cliquez sur **+ Ajouter → Raffinement sur une sélection nommée**.
3. Choisissez la sélection et la taille.

![Raffinement de la zone de contact de la bille](images/maillage_raffinement.png)

### Obtenir des hexaèdres

Sans réglage, une pièce est maillée en tétraèdres. Pour des hexaèdres, elle doit être une forme balayée : profil constant sur une
longueur, ou pièce de révolution.

1. Choisissez la face de départ, c'est-à-dire le profil.
2. Cliquez sur **+ Ajouter → Extrusion depuis les faces choisies**, ou **Révolution**.
3. Donnez le nombre de **Couches**, ou laissez **auto** pour suivre la taille des éléments.

Pour une révolution, l'axe est cherché automatiquement. S'il est faux, cliquez sur **Choisir l'axe (arête)…**, puis sur une arête droite.

Si la pièce ne s'y prête pas, elle reste en tétraèdres et la fiche le dit, dans **État**. Découpez-la alors en morceaux simples
dans la CAO, puis collez-les comme indiqué plus bas.

## 5. Relier les pièces

Par défaut, deux pièces qui se touchent sont **indépendantes** : elles se traversent si rien d'autre n'est défini. La branche
**Assemblage** liste les faces en vis-à-vis.

| Liaison | Effet | Quand l'utiliser |
| --- | --- | --- |
| **Coller** | Nœuds communs : les pièces n'en font plus qu'une | Pièce découpée pour le maillage, liaison parfaite |
| **Contact** | Prépare deux surfaces, sans définir le contact | Pièces qui peuvent glisser ou se décoller |
| **Aucune** | Rien | Contact défini plus tard sur les pièces entières |

Après **Contact**, cliquez sur **Définir le contact dans Modèle**. Sinon, les pièces ne se voient pas pendant le calcul.

Une pièce en hexaèdres peut être collée à une pièce en tétraèdres, en ordre **linéaire** seulement. SimulHub place des pyramides à
l'interface. Aucun calcul réel n'a encore validé ces pyramides dans le solveur : contrôlez les contraintes à cet endroit.

## 6. Mailler et contrôler

Cliquez sur **Mailler**. La ligne d'état, sous la vue, donne le nombre de nœuds et d'éléments. Cliquez ensuite sur **Résultat** pour lire
la qualité :

- **minSICN** va de 0 (élément écrasé) à 1 (élément parfait) ;
- les éléments sous 0,1 sont comptés à part. S'il y en a, réduisez la taille à cet endroit ou simplifiez la CAO ;
- une valeur nulle ou négative bloque la génération.

Après un changement de réglage, le maillage est dit **périmé**. Cliquez de nouveau sur **Mailler**.

**Écrire le .inp** est facultatif. Ce fichier sert à CalculiX, pas à OpenRADIOSS.

## Suite

[Construire le modèle](modele.md)
