# Construire le modèle

Version 0.1, 2026-12-25, pour SimulHub 8.0.

Ce chapitre ajoute au maillage les matériaux, les conditions, les contacts et les réglages du calcul, puis écrit les fichiers `.rad`.

Unités de tout le modèle : **mm, s, N, MPa, Mg** (tonne). La masse volumique de l'acier vaut donc 7,85 × 10⁻⁹ Mg/mm³, une vitesse
de 5 m/s s'écrit 5000 mm/s et l'accélération de la pesanteur 9810 mm/s².

## Le principe

Chaque ajout suit le même geste :

1. choisissez dans la vue l'endroit concerné, ou une sélection nommée ;
2. cliquez sur **+ Ajouter** et prenez l'élément voulu ;
3. complétez la fiche, à droite. Elle s'applique tout de suite.

Une alerte sur une ligne indique ce qui manque. Décochez **Active** pour écarter une ligne sans la perdre. C'est utile pour
comparer deux variantes.

## 1. Matériaux

Chaque pièce doit avoir un matériau.

1. **+ Ajouter → Matériau sur des pièces**.
2. Choisissez le matériau dans la **Bibliothèque**, puis la **Loi**.
3. Cochez les pièces.

La bibliothèque est commune à toutes vos études. Ouvrez-la par **Bibliothèques → Matériaux…** pour créer un matériau, l'importer ou
l'exporter. **Nouveau** demande un type, qui décide des paramètres à saisir. L'éditeur indique les champs encore à renseigner.
Remplissez **Source** : vous saurez plus tard d'où viennent les valeurs.

Pour changer une valeur dans une seule étude, utilisez **Paramètres de l'étude…**. La bibliothèque ne change pas.

Les valeurs livrées avec le suffixe « (demonstration) » sont des ordres de grandeur. **Ne les utilisez pas pour
dimensionner une pièce.**

## 2. Propriété solide

La propriété fixe la formulation des éléments. Elle est facultative : sans elle, SimulHub choisit d'après le maillage.

**Pièce métallique qui plie et se plastifie** : le choix automatique pour des hexaèdres (Isolid 24, un point d'intégration) peut être trop
raide. SimulHub vous prévient au moment de générer, sans bloquer. Essayez **H8C · 8 points** avec **Icpre : Pression constante**, comme dans la
démonstration **Ecrasement de tube**. Le calcul sera plus long.

## 3. Blocages et vitesses initiales

| Élément | Réglage |
| --- | --- |
| **Blocage** | Cochez les directions bloquées. Pour un solide, les translations suffisent |
| **Vitesse initiale** | Trois composantes, en mm/s |
| **Vitesse angulaire initiale** | En rad/s, sur le point de référence d'un corps rigide |

**Symétrie** : sur un plan de symétrie, bloquez seulement la translation perpendiculaire au plan. Pensez que forces, masses et énergies
sont alors celles de la partie modélisée.

Un repère incliné se définit avec le bouton **Repère global…** de la fiche, à partir de trois points : l'origine, un point sur X et un
point dans le plan XY.

## 4. Contacts

1. **+ Ajouter → Contact…**, puis choisissez un type.
2. Donnez à chaque rôle ses pièces ou sa sélection de faces.
3. Cliquez sur **Contrôler les jeux** pour repérer les pièces qui se traversent dès le départ.

![Contact entre la bille et la plaque](images/modele_contact.png)

| Type livré | Pour |
| --- | --- |
| **Contact entre deux corps** | Le cas courant |
| **Auto-contact d'un corps** | Une pièce qui se replie sur elle-même |
| **Impact avec auto-contact des deux corps** | Un choc avec de grandes déformations |
| **Perforation avec érosion** | Des éléments qui disparaissent pendant l'impact |
| **Nœuds contre une surface** | Un contact dissymétrique |
| **Collage de deux maillages** | Deux pièces liées, avec des maillages différents |

Le frottement est vide, donc nul par défaut. Réglez-le dans **Paramètres de l'étude…**.

**Corps souple contre corps raide** : un calcul de caoutchouc contre acier a divergé avec la raideur de contact par défaut. Le type
« Contact entre deux corps (demonstration) », avec Istf = 4, a corrigé ce cas.

Le contrôle des jeux ne voit pas tout, par exemple deux arêtes qui se croisent. Le listing du Starter reste la référence.

## 5. Corps rigides, liaisons et articulations

Ces éléments s'appuient sur un **point de référence**, placé par coordonnées ou au centre d'une sélection.

- **Corps rigide (/RBODY)** : les nœuds choisis se déplacent ensemble. Placez le point de référence au centre du corps, car
  SimulHub y met le centre de gravité.
- **Liaison cinématique (/RBE2)** : les nœuds suivent le point, dans les directions cochées.
- **Répartition (/RBE3)** : le point suit la moyenne des nœuds, sans les raidir.
- **Articulation ou ressort** : relie deux points portés par deux corps rigides différents, par exemple avec un pivot ou une glissière.

Pour articuler un corps ailleurs qu'en son centre, ajoutez un second point et cochez-le dans les **Points entraînés** du corps
rigide. La **raideur de blocage** (Kn) est alors obligatoire. La démonstration **Levier sur pivot** montre un montage complet.

## 6. Durée et sorties

Ouvrez l'onglet **Calcul**, puis **Durée et sorties**.

![Durée et sorties du calcul](images/calcul_duree.png)

| Réglage | Rôle |
| --- | --- |
| **Nom du calcul** | Nom des fichiers. Changez-le pour garder les résultats précédents |
| **Durée (s)** | Durée simulée, pas durée du calcul |
| **Intervalles ANIM** | Nombre d'images pour la vue 3D. Chacune prend de la place sur le disque |
| **Intervalle TH (s)** | Temps entre deux points des courbes. Prenez-le bien plus petit que le phénomène étudié |
| **Résultats ANIM** | Champs visibles en 3D. Cochez-les avant le calcul : ils ne s'ajoutent pas après |

Cochez au moins le déplacement, la contrainte de von Mises et, pour un métal plastique, la déformation plastique.

### Réglages Engine

Laissez le pas de temps **Automatique** pour un premier calcul. Le *mass scaling* et l'AMS accélèrent le calcul en ajoutant de la
masse, réelle ou numérique. Ils peuvent fausser un phénomène rapide. Si vous les utilisez, demandez la sortie **Masse ajoutée** et comparez
avec un calcul sans ce réglage.

## 7. Chargements

**+ Ajouter → Ajouter un chargement**, puis choisissez la grandeur, la cible et la direction. La courbe a deux colonnes, le temps et la valeur, que vous
pouvez coller depuis un tableur.

| Grandeur | À savoir |
| --- | --- |
| **Force distribuée (N)** | Force **totale**, répartie sur la sélection |
| **Force par nœud (N)** | Appliquée à **chaque** nœud : le total dépend du maillage |
| **Pression (MPa)** | Sur des faces, positive suivant la normale sortante |
| **Accélération volumique** | Pour la pesanteur. Choisissez une sélection qui contient les pièces entières |
| **Déplacement, vitesse, accélération imposés** | Sur un axe non bloqué |

Vérifiez le sens de la flèche dans la vue. Pour un chargement presque statique, montez la charge progressivement : une charge
appliquée d'un coup fait osciller la pièce.

## 8. Historiques

Un historique enregistre une grandeur à un endroit, avec beaucoup plus de points que la vue 3D. Prévoyez au moins le déplacement
d'un point utile et la force de chaque contact. Sans historique, vous n'aurez pas la courbe correspondante.

## 9. Vérifier et générer

1. Ouvrez **Vérifier et générer**.
2. Corrigez les points bloquants : un clic ouvre la fiche concernée.
3. Lisez les points à vérifier. Ils ne bloquent pas, mais méritent une réponse.
4. Cliquez sur **Générer les deux .rad**.

Les fichiers sont écrits dans `modele`. **Le fichier `.shm` fait foi** : si vous retouchez un `.rad` à la main, la prochaine génération
le remplacera. SimulHub demande alors confirmation et garde une copie dans `_radedit`.

## Suite

[Lancer et suivre un calcul](calcul.md)
