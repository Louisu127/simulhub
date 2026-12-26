# M16 — Socle matériaux et formulations

Version 1.1, 26 décembre 2026. M16.1 : socle documentaire et métier.
M16.2 : propriétés thermiques documentaires dans la bibliothèque.
La composition des cartes, le maillage et le format .shm restent inchangés.

## Contrat du schéma

Les profils existants décrivent déjà la loi mécanique, la rupture et la
viscosité. M16.1 ne modifie pas ces profils ni le format JSON de la
bibliothèque (4 ou 5). Les métadonnées nouvelles vivent exclusivement
dans le TOML livré, par modèle de genre `loi`.

Exemple sur une loi élastique déjà supportée (extrait de la déclaration) :

```toml
capacites = { formulations = { lagrangienne = "compatible" }, source = "M5 : Starter réel du 24/12/2026, solides ; collaboration/MATERIAUX.md" }
```

- Formulations reconnues : `lagrangienne`, `ale`, `eulerienne`, `sph`.
- Chaque statut est `compatible`, `incompatible` ou `inconnue`. Une
  formulation absente est inconnue, pas implicitement autorisée ou interdite.
- La clé facultative `equation_etat` décrit une EOS : `inconnue`, `aucune`,
  `integree`, `separee`. C'est une description, non un moteur de composition.
- Une capacité affirmative ou négative doit citer sa source. Un mauvais type,
  une clé inconnue, un statut non reconnu ou une capacité sur une rupture ou
  viscosité est refusé à la lecture du schéma.
- `modele.capacites.compatibilite(formulation)` expose l'état ; le filtre
  optionnel `schema.modeles_du_genre("loi", formulation=...)` retourne
  uniquement les compatibilités explicitement confirmées. Sans filtre,
  les appelants historiques obtiennent exactement les mêmes profils.
- Les 16 profils solides livrés sont renseignés uniquement pour la
  formulation lagrangienne, à partir de la vérification M5. Les autres
  formulations et les EOS restent inconnues dans le catalogue livré.

Ce filtre n'est pas encore appelé par les dialogues ni par le générateur
existant : son intégration sera effectuée avec les nouvelles formulations,
après vérification de leur compatibilité réelle.

## Unités communes

Les unités suivantes sont maintenant disponibles dans le schéma, sans
ajout de paramètres ni de cartes : J/kg, kJ/kg, J/(kg.K), kJ/(kg.K),
W/(m.K) et 1/K. Une énergie massique et une chaleur massique ne sont pas
interchangeables, même si leurs exposants mécaniques coïncident (M3).
Le kelvin n'est pas converti dans les systèmes de deck (U4).

## M16.2 — Fiches thermiques des matériaux usuels

L'onglet « Thermique (non exportée) » apparaît pour tous les types et reste
visible en saisie guidée. Trois nouvelles valeurs facultatives : chaleur
massique Cp (J/(kg.K)), conductivité isotrope (W/(m.K)) et dilatation
linéaire isotrope (1/K). Aucune valeur par défaut. La source et la
description existantes de la fiche permettent d'indiquer la provenance.

Le groupe est déclaré `documentaire = true` : ses champs restent accessibles
quel que soit le profil et ne doivent pas être référencés par une composition
de carte. Le schéma refuse une telle association. La chaleur massique
ne remplace pas automatiquement la capacité thermique volumique existante.

Le contrôle de saisie exige Cp strictement positive, conductivité positive ou
nulle, et une valeur finie (coefficient de dilatation signé autorisé).
Le contrôle utilise l'unité déclarée du paramètre. À l'import, les règles
historiques de conversion et de conservation sont inchangées ; les minimums
sont contrôlés à l'édition, pas au chargement du JSON.

Les fiches sont stockées et échangées par le JSON 4/5 existant ; aucun
nouveau format. Aucun changement de MAT ni activation du calcul thermique.

## Limites et suite

Aucune nouvelle loi, y compris LAW97, ni carte EOS n'est générée par ces
lots. Pas de prise en charge spécialisée de modèles de détonation. Le
travail concerne le socle générique commun pour les applications
multiphysiques non énergétiques et la préparation du futur chantier
thermomécanique. Aucun modèle ou paramètre de matière énergétique
n'est ajouté.

Suite proposée : lois fluides inertes et EOS non réactives ; vérification
des CFG et contrôles de compatibilité ; puis interface, ALE/eulérien,
interactions fluide-structure, SPH et visualisation selon la feuille de route.
Ne pas déclarer une loi opérationnelle sur la seule base de ses métadonnées.
Les futures propriétés thermiques doivent être associées à des cartes
vérifiées ; les unités seules ne signifient pas que le couplage est disponible.

## Vérification

```text
python -m unittest discover -s tests -p test_hub_m16_materiaux.py
```

8 tests ciblés réussis sous Linux en Python 3.12 et 3.13 : filtre,
anciens schémas, états, refus, unités, aller-retour JSON 4/5 et égalité
de la composition élastique dans deux systèmes d'unités. Compilation
vérifiée. Pas de suite pytest (indisponible), pas d'essai Qt, Windows,
CFG réel ou solveur pour ce lot.

M16.2 : 13 tests métier réussis, 1 test Qt ignoré (PySide6 absent),
sous Python 3.12 et 3.13 ; compilation réussie. Import/export, unités,
contrôles et égalité RAD vérifiés. Le CFG réel est inaccessible dans
l’environnement de cette session ; pas de nouvelle composition EOS ni
validation solveur.
