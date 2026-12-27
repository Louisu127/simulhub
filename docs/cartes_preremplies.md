# Catalogue commun de cartes RAD préremplies

Le catalogue documentaire est indépendant des bibliothèques de matériaux
et de contacts, des ressources du solveur et du modèle ouvert. Son rôle
est de conserver et classer des documents textuels, pas d'interpréter
les cartes. L'édition manuelle des cartes reste dans RadEdit Legacy.

## Utilisation du catalogue

Sur la page Modèle, même sans étude ouverte : **Bibliothèques → Cartes
préremplies…**.

- **Ouvrir…** : charger un catalogue JSON.
- **Importer…** : réunir les fiches d'un autre catalogue dans la copie de travail.
- Rechercher par nom, description ou famille, ou filtrer par famille.
- Consulter les métadonnées et le texte en lecture seule.
- **Retirer** : supprimer une fiche de la copie de travail.
- **Enregistrer sous…** : enregistrer le catalogue complet en JSON.

Le [fichier d'exemple](cartes_preremplies_exemple.json) fournit deux fiches
fictives pour vérifier le parcours. Le texte conserve ses caractères et
ses sauts de ligne dans le JSON. La lecture et l'écriture du catalogue
ne vérifient que l'enveloppe et les types des métadonnées, jamais le contenu
du document, sa pertinence numérique ni la cohérence avec un modèle.
Le catalogue ne produit pas de fichiers de calcul.

## Format documentaire

Le format 2 est un objet JSON avec `format_cartes` valant 2 et `cartes`
contenant une liste de fiches. Chaque fiche possède :

- `nom` : nom explicite indépendant du titre RAD ;
- `type` : famille documentaire, chaîne non vide ;
- `description` : texte facultatif ;
- `unites` : chaînes `masse`, `longueur`, `temps` ; elles peuvent rester
  inconnues ou vides tant que la fiche reste documentaire ;
- `texte` : contenu textuel opaque, même incomplet.

La version 1 de l'aperçu précédent reste lisible et est réenregistrée
au format 2. Aucun changement de format du .shm ni des bibliothèques
de matériaux et contacts.

## Raccordements au modèle

Le catalogue peut classer toutes les familles validées. La colonne
« Affectation » indique uniquement les raccordements fonctionnels,
pas les documents qu'on peut stocker.

| Famille | Cartes | Cible dans le modèle | Affectation |
| --- | --- | --- | --- |
| Matériaux | /MAT | Pièces | Profil LAW1 reconnu |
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

- **Matériau** : ouvrir la bibliothèque de matériaux, cliquer sur
  **Importer…**, sélectionner le JSON, puis enregistrer les fiches
  converties et les affecter aux pièces comme auparavant.
- **Propriété** : créer ou sélectionner une propriété solide dans le
  modèle, choisir **Cartes préremplies…**, sélectionner le JSON et la fiche.
  Les réglages reconnus sont chargés sans modifier le nom, les pièces ni
  l'état actif de la propriété de l'étude.

Les raccordements sont séparés dans `rad_cartes_affectation.py`.
Ils ne proposent que les profils reconnus et convertibles en données
structurées. Les autres fiches restent dans le catalogue et ne bloquent
pas les fiches raccordées. Les contrôles d'affectation et les contrôles
habituels de l'exporteur restent inchangés. Aucun texte documentaire n'est
recopié automatiquement dans un deck.

Voir aussi le [format de la bibliothèque de matériaux](../outils/RadEdit/rad_materiaux_format.md).
