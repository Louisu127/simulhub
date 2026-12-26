# Bibliothèque commune de cartes RAD préremplies

Cette bibliothèque est indépendante des bibliothèques de matériaux et de
contacts. Un même fichier JSON peut contenir plusieurs familles. Les fiches
du modèle proposent uniquement les entrées compatibles avec leur fonction.
L'édition manuelle de cartes RAD reste dans RadEdit Legacy.

## Périmètre validé et couverture

Les familles ci-dessous constituent la classification validée par Louis.
La présence d'une famille dans cette liste ne signifie pas que son import
est implémenté.

| Famille | Cartes | Cible dans le modèle | État |
| --- | --- | --- | --- |
| Matériaux | /MAT | Pièces | LAW1 autonome |
| Propriétés | /PROP | Pièces | SOLID standard en petites déformations |
| Critères de rupture | /FAIL | Matériau compatible | À étudier |
| Viscosité | /VISC | Matériau compatible | À étudier |
| Équations d'état non réactives | /EOS | Matériau compatible | À étudier |
| Contacts | /INTER | Surfaces et groupes | À étudier |
| Conditions limites | /BCS | Nœuds | À étudier |
| Chargements mécaniques | /CLOAD, /PLOAD | Nœuds et surfaces | À étudier |
| Mouvements imposés | /IMPDISP, /IMPVEL, /IMPACC | Nœuds | À étudier |
| Liaisons | /RBODY, /RLINK | Groupes de nœuds | À étudier |
| Fonctions | /FUNCT | Paramètre compatible | À étudier |
| Repères | /SKEW | Entité ou condition | À étudier |
| Réglages du calcul | Engine, /TH, /SECT, /ANIM… | Modèle ou sélection | À étudier |

## Utilisation

Télécharger ou copier [le fichier d'exemple](cartes_preremplies_exemple.json).
Il contient un matériau fictif et une propriété solide standard pour vérifier
le parcours, pas des données qualifiées.

- **Matériau** : ouvrir la bibliothèque de matériaux, choisir **Importer…**,
  sélectionner le JSON, choisir les matériaux à ajouter, renommer, remplacer
  ou ignorer, puis enregistrer. Affecter ensuite le matériau à une pièce
  comme d'habitude. Le profil de loi élastique est renseigné.
- **Propriété** : créer ou sélectionner une propriété solide dans le modèle,
  cliquer sur **Cartes préremplies…**, choisir le même fichier JSON, puis
  sélectionner sa carte. Les réglages sont chargés en conservant le nom,
  l'affectation aux pièces et l'état actif de la propriété de l'étude.

Le fichier source n'est jamais modifié. Chaque lecteur transforme les
champs reconnus en données structurées du modèle existant. Les identifiants
sont attribués par le générateur et les unités sont converties normalement.
Il n'y a pas de copie littérale de texte RAD dans un deck, ni de modification
du format des études ou des bibliothèques existantes.

## Format et limites

- `format_cartes` vaut 1 ; `cartes` est une liste d'entrées.
- Chaque entrée contient `type`, `unites` (masse, longueur, temps, codes
  existants de SimulHub), et `texte` (une carte autonome), avec `description` facultative. Le nom est le titre
  de la carte. Conserver les lignes et les colonnes fixes du format RAD.
- `materiau` : /MAT/ELAST ou /MAT/LAW1, avec la masse volumique initiale,
  E et nu. RHO_O reste vide.
- `propriete` : /PROP/SOLID ou /PROP/TYPE14, profil standard en petites
  déformations (Ismstr = 1), formulations 14, 17 ou 24. Les autres champs
  doivent correspondre aux réglages standard de SimulHub ; un champ non
  reconnu n'est pas ignoré. Les contrôles de compatibilité du maillage
  continuent de s'appliquer avant l'export.
- Les cartes supplémentaires, unités inconnues, types non raccordés,
  valeurs non finies et champs supplémentaires sont refusés. Une carte
  invalide annule la lecture du fichier entier.

Voir aussi le [format de la bibliothèque de matériaux](../outils/RadEdit/rad_materiaux_format.md).
