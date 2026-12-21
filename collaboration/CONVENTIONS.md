# Conventions de travail

## Branches et fichiers partagés

- Partir du dernier commit vérifié de la cible. Annoncer la branche et le lot dans le journal. Ne pas écraser le travail d’un autre contributeur.
- Avant publication, comparer le diff à la cible, vérifier les PR concurrentes et séparer les modifications sans rapport. Ne pas publier de bibliothèques personnelles, chemins locaux, données utilisateur, exécutables ou résultats de calcul privés.
- Les configurations bureau et serveur, le catalogue anglais, les formats persistants et le cœur RadEdit sont partagés. Décrire toute différence de comportement et vérifier les consommateurs concernés.
- Documenter les changements dans les en-têtes de modules et les guides concernés. Conserver les décisions et les historiques existants.

## Architecture et compatibilité

- Métier et sérialisation dans `mailleur/`, composition partagée dans `radcoeur/`, Qt dans `bureau/`, rendu dans `vue3d/`. Garder les tests métier indépendants de Qt.
- Le .shm est la source de l’étude. Préserver les versions lisibles, refuser une version inconnue et éviter toute rétrogradation silencieuse. Les tags Gmsh sont temporaires. Une cible ambiguë exige une réparation explicite.
- Respecter les largeurs de champs et les unités du Starter. Vérifier les deux .rad et la protection des fichiers retouchés. Ne pas déduire la validité physique du seul code retour du solveur.
- Texte utilisateur en français via `tr` ou `marquer`. Mettre à jour et traduire le catalogue anglais sans perdre les traductions existantes.

## Vérification depuis la racine

Utiliser le Python de SimulHub. Choisir les modules pertinents et consigner précisément ce qui a été exécuté.

```text
python -m pytest tests/test_hub_reperes.py tests/test_hub_export_rad.py
python outils/langues/maj_catalogues.py simulhub --verifier
python -m pytest
```

Le dépôt collecte les fichiers `tests/test_hub_*.py`. Pour RadEdit, utiliser aussi sa suite dédiée dans `outils/RadEdit`. Après ajout de textes, lancer `python outils/langues/maj_catalogues.py simulhub`, compléter les traductions et vérifier le catalogue. Distinguer les essais hors écran, Windows, Gmsh réel et solveur réel. Indiquer les tests ignorés ou en échec.
