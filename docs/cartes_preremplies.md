# Bibliothèque de cartes RAD préremplies

Premier périmètre : cartes matériaux élastiques linéaires autonomes
(`/MAT/ELAST` et `/MAT/LAW1`). Les autres mots-clés ne sont pas importés
par ce format.

## Utilisation

1. Télécharger ou copier [le fichier d'exemple](cartes_elastiques_exemple.json).
   Il contient une carte fictive destinée à vérifier le parcours d'import,
   pas une fiche matériau qualifiée.
2. Préparer un fichier JSON du même format. Chaque entrée possède un
   type (`materiau`), les unités d'entrée de la carte source et son texte RAD.
   Conserver les lignes et les colonnes fixes du format RAD.
3. Dans SimulHub, ouvrir la bibliothèque de matériaux, cliquer sur **Importer…**
   et choisir le fichier JSON. La boîte d'import existante propose les
   matériaux à ajouter, renommer, remplacer ou ignorer.
4. Enregistrer la bibliothèque, puis choisir le matériau dans la fiche de la
   pièce. Le profil de loi est déjà renseigné : Élastique linéaire (LAW1).

La bibliothèque source n'est jamais modifiée. À l'import, chaque carte devient
une fiche matériau structurée. Les valeurs sont normalisées dans les unités
du schéma ; à l'affectation, le générateur habituel alloue un identifiant et
convertit les valeurs dans les unités du deck de calcul. Le texte de la carte
n'est donc pas recopié littéralement. Le format de la bibliothèque de
matériaux et celui des études ne changent pas.

## Format et limites

- `format_cartes` vaut 1 ; `cartes` est une liste.
- Les unités `masse`, `longueur`, `temps` sont obligatoires et utilisent les
  codes déjà reconnus par SimulHub (par exemple kg, m, s).
- Une entrée contient une carte LAW1 autonome : en-tête, titre,
  masse volumique initiale, puis E et nu (champs de 20 colonnes).
  Les lignes de commentaires et lignes vides sont ignorées.
- Les cartes supplémentaires, unités inconnues, champs supplémentaires,
  types non pris en charge et valeurs non finies sont refusés. Une carte
  invalide annule la lecture du fichier entier avant toute modification.
- Pour cette première étape, seules les cartes élastiques décrites ci-dessus
  sont compatibles. Il n'y a pas de nouvel éditeur de texte RAD.

Voir aussi le [format de la bibliothèque de matériaux](../outils/RadEdit/rad_materiaux_format.md).
