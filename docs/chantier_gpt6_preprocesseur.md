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

## Premier prototype présent sur cette branche

`mailleur/hub_identite_cao.py` introduit une première API isolée :
- signature géométrique de pièce ;
- création d'un registre UUID ;
- réconciliation conservatrice ;
- rapport des pièces conservées, nouvelles, disparues et ambiguës.

Ce prototype n'est pas encore branché au `.shm` ni aux définitions. Sa
signature basée sur le nom, les types de faces, leur nombre et la boîte
englobante est un filtre initial, pas une preuve d'identité topologique.
Il ne traite pas encore les divisions/fusions, ni les modifications
géométriques mineures. Il faut le valider et faire évoluer sa stratégie avant
de l'utiliser pour réaffecter des définitions physiques.

## Critères d'acceptation

- Une renumérotation des tags ne change pas l'identité persistante d'une pièce
  reconnue sans ambiguïté.
- Une ambiguïté est rapportée et bloque l'affectation automatique.
- Une pièce disparue ne laisse pas de définition orpheline silencieuse.
- Un ancien `.shm` reste ouvrable après migration explicite et sauvegarde.
- Une génération Starter/Engine est reproductible et ne modifie pas le modèle
  source sans action explicite.
- Chaque nouvelle fonction dispose de tests unitaires, dont des cas limites.
