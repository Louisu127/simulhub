# Chantier GPT-6 — préprocesseur CAO

## Intention

Cette branche est une proposition indépendante, issue de l'audit de
`chantier-mailleur`. Elle conserve le pipeline existant :

```text
STEP -> Gmsh -> INP -> inp2rad -> Starter initial
                                      |
.shm (source de vérité) -> définitions métier -> Starter final + Engine
```

Aucune réécriture du convertisseur INP2RAD n'est prévue. Le travail doit
s'appuyer sur `radcoeur` et éviter de dupliquer sa connaissance des cartes.

## Principes de conception

1. Le fichier `.shm` reste la source de vérité du prétraitement.
2. Les tags Gmsh sont des références temporaires, pas des identifiants métier.
3. Les définitions physiques doivent référencer des identifiants SimulHub
   persistants ; les tags courants ne servent qu'à l'export.
4. Une correspondance incertaine ne doit jamais être appliquée silencieusement.
5. Les cartes génériques sont décrites par les fichiers CFG OpenRADIOSS ;
   les objets métier complexes utilisent des compositeurs spécialisés.
6. La génération du Starter et de l'Engine doit être déterministe et
   reproductible depuis le seul contenu du `.shm`.

## Lots proposés

### Lot A — identité des pièces

- Ajouter un UUID persistant par pièce dans le modèle.
- Construire un rapport de réconciliation à chaque relecture de CAO.
- Distinguer les correspondances certaines, les nouvelles pièces, les pièces
  disparues, les divisions/fusions et les ambiguïtés.
- Ne pas réaffecter un matériau, un contact ou une condition si la pièce n'a
  pas été retrouvée sans ambiguïté.
- Migrer les anciens modèles en attribuant une identité aux pièces courantes,
  avec un rapport indiquant que l'historique antérieur n'est pas récupérable.

### Lot B — modèle métier commun

- Introduire des références de pièces par UUID dans matériaux, conditions,
  contacts et liaisons.
- Garder une couche de résolution UUID -> tag Gmsh -> groupes INP/RADIOSS.
- Centraliser les règles de renommage/suppression des sélections.
- Valider les références avant toute génération de fichier.

### Lot C — moteur de cartes

- Exploiter les CFG pour les cartes simples.
- Réserver les compositeurs spécialisés aux cartes multi-entités ou aux
  objets métier.
- Décrire explicitement les dépendances entre cartes, groupes, surfaces,
  propriétés, matériaux et courbes.
- Ajouter des validations métier avant l'écriture du Starter.

### Lot D — Engine et fonctionnalités de calcul

- Modèle de données Engine indépendant des widgets.
- Paramètres de calcul, contrôles, sorties, courbes et pas de temps.
- Génération contrôlée du fichier Engine et tests de non-régression.

### Lot E — couverture du maillage

- Étudier et intégrer les changements C3D15 de `main`.
- Étendre l'ouvrier Gmsh aux types effectivement convertibles.
- Ajouter ensuite pyramides, prismes quadratiques et coques selon les
  capacités réelles de Gmsh et les cartes RADIOSS cibles.

## Lot A / début B — implémentation intégrée

Le format .shm 2 est désormais produit après lecture d'une CAO. Le registre
`identites_cao` contient les UUID, noms, signatures, tags de projection,
empreinte du STEP et version Gmsh. Les références dans les sélections de
volumes, matériaux, conditions et rôles de contact sont des UUID sur disque.
À la lecture elles sont projetées vers les tags pour rester compatibles avec
les widgets et le pipeline INP2RAD existants.

- Une permutation de tags est appliquée simultanément à toutes les références.
- Une signature OCC combine masse, centre, boîte et inertie du solide et de
  ses faces, indépendamment de la triangulation. En absence de mesures OCC,
  repli sur la triangulation canonique, pas sur la seule boîte.
- Une correspondance exacte et unique conserve l'UUID. Pour un import du même
  contenu et par la même version Gmsh, une table de signatures identique
  permet aussi de maintenir les tags des pièces géométriquement identiques.
- Les pièces non reconnues sont préservées avec un tag négatif (orphelin).
  Il n'est jamais réutilisé comme tag Gmsh, même si le volume initial est
  recréé. Les définitions restent éditables et la génération Starter refuse
  les affectations manquantes ; l'export INP refuse une sélection de volumes
  partiellement orpheline. Décocher la pièce en défaut et cocher son remplaçant,
  ou remplacer la sélection nommée, est une réparation explicite.
- Migration v1 : un ancien tag n'est repris que si l'empreinte du STEP est
  renseignée et inchangée et le volume existe (le nom d'une pièce retenue
  doit aussi concorder). Historique des tags antérieurs non récupérable.
- Le cache géométrique dépend du contenu et de la version Gmsh installée.
  Une CAO modifiée depuis l'affichage interdit la sauvegarde et l'export ;
  la relecture invalide le maillage précédent. Le second import avant maillage
  contrôle aussi les volumes via les signatures OCC disponibles.

La signature OCC est un indice, pas une preuve d'identité topologique.
Elle peut manquer une modification aux mêmes caractéristiques métriques,
ou refuser une pièce pourtant équivalente. Pas de reconnaissance automatique
des fusions, divisions ou déformations ; les pièces non reconnues exigent
une réaffectation. Les sélections de faces et points, et les liaisons de
maillage par faces, suivent encore leur ancien mécanisme de repères MF7/MF13.
Il faudra leur étendre l'identité persistante au prochain lot.

Les tests du registre et de la projection sont indépendants de Qt/Gmsh.
`python -m unittest discover -s tests -p test_hub_modele_identites.py -v`
exécute les scénarios d'intégration sans la suite pytest complète. À vérifier
sur un poste équipé : interface Qt, Gmsh réel et Starter OpenRADIOSS.

## Critères d'acceptation

- Une renumérotation des tags ne change pas l'identité persistante d'une pièce
  reconnue sans ambiguïté.
- Une ambiguïté est rapportée et bloque l'affectation automatique.
- Une pièce disparue ne laisse pas de définition orpheline silencieuse.
- Un ancien `.shm` reste ouvrable après migration explicite et sauvegarde.
- Une génération Starter/Engine est reproductible et ne modifie pas le modèle
  source sans action explicite.
- Chaque nouvelle fonction dispose de tests unitaires, dont des cas limites.
