# SimulHub — Audit du préprocesseur après intégration à main

**Auteur :** Codex  
**Date :** 24 décembre 2026  
**Version auditée :** SimulHub 7.5  
**Commit audité :** `1398d7ef131896cf52dd0338732251c7b4960a32`

> Note lors de la publication : depuis l'audit, la branche main contient la préparation de la préversion 8.0-pre1 (commit `c070f4c`). Les changements concernent la version, les workflows, leurs tests et la documentation ; les modules du préprocesseur audités n'ont pas changé. Le journal rapporte un essai d'installation Windows sur GitHub, avec chargement de Gmsh et maillage d'un cube. Cela ne vaut pas validation utilisateur ni exécution du Starter et de l'Engine.

## 1. Objet de l’audit

Évaluer l’état du chantier du préprocesseur après son intégration à main, vérifier la finalisation de M8 par Claude, identifier les fonctionnalités manquantes et définir les prochaines priorités de développement.

L’audit repose sur la lecture du code source, des tests, des PR fusionnées et de la documentation de collaboration. Aucune modification du code ni nouvelle exécution complète des tests n’a été effectuée.

## 2. Conclusion générale

L’intégration à main est acceptable du point de vue de la couverture fonctionnelle.

L’essentiel du périmètre défini pour les milestones M1 à M9 est implémenté. Aucun manque fonctionnel identifié ne justifie une annulation de la fusion.

En revanche, la validation pratique initialement prévue avant l’intégration reste à terminer.

SimulHub entre désormais dans une phase de maturation et de fiabilisation. La priorité doit être donnée à la robustesse des fonctionnalités existantes plutôt qu’à l’augmentation de leur nombre.

## 3. Audit de M8 — Familles d’éléments

### 3.1. Fonctionnalités livrées

Les PR 61, 71, 79 et 80 permettent de disposer des fonctionnalités suivantes :

- Tétraèdres linéaires et quadratiques : 4 et 10 nœuds.
- Hexaèdres linéaires et quadratiques : 8 et 20 nœuds.
- Prismes linéaires et quadratiques : 6 et 15 nœuds.
- Pyramides linéaires : 5 nœuds.
- Transition conforme entre maillages hexaédriques et tétraédriques par pyramides.
- Maillage indépendant par pièce.
- Maillage par balayage et révolution.
- Révolution complète des secteurs compatibles.
- Persistance, affichage, sélection et export RAD des familles solides prises en charge.

La phase 2 de M8 réalisée par Claude est cohérente avec la phase 1 réalisée par Codex.

Les transitions sont testées avec Gmsh réel. Les tests vérifient notamment la conformité des interfaces, la conservation du volume, la qualité des éléments, l’extraction des surfaces et la relecture des connectivités RAD.

### 3.2. Réserves sur les tests

Le test `test_paire_rad_complete` dans [tests/test_hub_m8_transitions.py](../../tests/test_hub_m8_transitions.py) utilise un modèle provisoire sans matériaux affectés.

Il vérifie la composition des cartes de chargement, de liaison rigide et d’historique, ainsi que la relecture des connectivités du Starter. Il ne valide pas cependant l’exécution d’un modèle complet par OpenCourant.

Par ailleurs, la fermeture des surfaces est vérifiée, mais la compatibilité effective d’un contact complet avec un maillage mixte doit encore être confirmée.

Ces remarques constituent des compléments de validation, pas une remise en cause de l’implémentation.

### 3.3. Travaux résiduels de M8

| Référence | Travail | Priorité |
|---|---|---|
| M8-R1 | Vérifier les pyramides et BRICK dégénérés avec le Starter et l’Engine réels | Haute |
| M8-R2 | Vérifier les prismes quadratiques exportés en BRIC20 dégénérés | Haute |
| M8-R3 | Vérifier les contacts, historiques temporels et sections de mesure sur des maillages mixtes | Haute |
| M8-R4 | Tester les transitions sur des géométries complexes et courbes | Moyenne |
| M8-R5 | Vérifier la qualité des transitions avec de forts écarts de taille de maille | Moyenne |
| M8-R6 | Améliorer le balayage des pièces comportant des interfaces partiellement collées | Moyenne |
| M8-R7 | Généraliser les configurations de révolution complète avec pièces collées | Moyenne |
| M8-R8 | Étudier les alternatives aux transitions pyramidales quadratiques | Basse |

Les transitions conformes du second ordre ne doivent pas être activées sans disposer d’une connectivité compatible avec le solveur.

**M8 peut être considéré comme terminé en développement dans son périmètre actuel, limité aux éléments solides.**

## 4. État de la feuille de route

| Lot | Périmètre | État |
|---|---|---|
| M1 | Contrôles préalables et fichiers RAD | Implémenté |
| M2 | Persistance des sélections CAO | Implémenté |
| M3 | Intégration à main | Terminé |
| M4 | Conditions, chargements et repères | Implémenté |
| M5 | Matériaux, propriétés et rupture | Implémenté |
| M6 | Contacts et liaisons | Implémenté |
| M7 | Paramétrage Engine et historiques | Implémenté |
| M8 | Familles d’éléments solides | Implémenté |
| M9 | Ergonomie et performances | Périmètre principal implémenté |
| M10 | Modèles de démonstration | Reporté |
| M11 | Validation pratique | En cours |

Les mentions « implémenté » ne constituent pas une validation utilisateur ou une qualification par le solveur.

## 5. Dette fonctionnelle identifiée

### 5.1. Maillage

- Coques et maillage de surfaces moyennes.
- Poutres et éléments unidimensionnels.
- SPH et ALE.
- Généralisation des transitions entre familles d’éléments.
- Configurations complexes de balayage et de révolution.

### 5.2. Matériaux

- Courbes de traction LAW70.
- Définition tabulée des coefficients PRONY.
- Extension progressive des lois de matériaux et de rupture.
- Vérification des limitations décrites dans [MATERIAUX.md](../../collaboration/MATERIAUX.md).

La vérification des 32 combinaisons de loi, viscosité et rupture sur les CFG réels réalisée dans la PR 81 constitue une base satisfaisante. Elle ne remplace pas un essai du Starter.

### 5.3. Contacts et liaisons

- Soudures par points.
- Éléments spécifiques de connexion et de collage.
- Ressorts non linéaires.
- Précharge et rupture des liaisons.
- MPC, RLINK et autres liaisons spécialisées.
- Contacts sur arêtes et lignes.
- Types d’interfaces précédemment exclus du périmètre M6.

Les exclusions décidées par Louis restent applicables.

### 5.4. Paramétrage Engine

- Calculs comportant plusieurs phases Engine.
- Redémarrages avancés.
- Gestion du pas de temps par groupe.
- Définition automatique et visualisation des sections de mesure par un plan.
- Capteurs et autres fonctionnalités avancées.

Ces fonctions ont été volontairement reportées lors de la finalisation de M7.

### 5.5. Ergonomie

- Annulation et rétablissement des modifications (Ctrl+Z et Ctrl+Y).
- Sélection multiple par rectangle.
- Persistance de la visibilité des pièces.
- Optimisation des performances sur les grands assemblages.

L’annulation et le rétablissement constituent le manque ergonomique le plus significatif par rapport à un préprocesseur industriel.

Leur implémentation devra porter sur le modèle métier dans son ensemble, et non uniquement sur les widgets Qt.

## 6. État des tests

Les dernières vérifications documentées à la date du commit audité, après intégration et nettoyage, indiquent :

- 2 120 tests SimulHub réussis sous Linux.
- 724 tests RadEdit réussis.
- 19 tests ignorés au total.
- Aucun échec.

Les PR 82, 83 et 84 corrigent les problèmes rencontrés lors des tests Windows, notamment l’accumulation des fenêtres Qt, les boîtes de dialogue bloquantes et les hypothèses incorrectes sur les dossiers d’études.

Louis indique disposer désormais d’une suite Windows propre.

Il reste nécessaire de distinguer :

1. La réussite des tests automatisés.
2. La conformité des fichiers générés aux spécifications du solveur.
3. L’acceptation effective des fichiers par le solveur.
4. La validation ergonomique par Louis.
5. La validation physique des simulations.

SimulHub est responsable de la fidélité de la traduction du modèle construit par l’utilisateur vers les fichiers RAD. La résolution numérique relève d’OpenCourant.

## 7. Proposition de feuille de route post-intégration

### F1 — Fiabilisation par l’utilisation réelle

**Priorité immédiate.**

- Recueillir les anomalies rencontrées par Louis.
- Corriger les erreurs de génération RAD en priorité.
- Vérifier les problèmes de persistance, de sélection et de maillage.
- Associer chaque correction significative à un test de non-régression.
- Capitaliser les résultats des essais M8 résiduels.

### F2 — Modèles de démonstration

Construire progressivement quatre études modifiables dans SimulHub :

- Poutre en flexion, modélisée en éléments solides.
- Compression d’un élastomère.
- Contact dynamique entre une bille et une plaque.
- Assemblage mécanique comportant différentes familles de solides et des liaisons.

Ces modèles servent à démontrer les capacités du logiciel, faciliter la prise en main et reproduire les anomalies. Ils ne constituent pas une qualification physique automatique du solveur.

### F3 — Maturation ergonomique

- Introduire un historique des modifications.
- Ajouter l’annulation et le rétablissement.
- Améliorer les outils de sélection 3D.
- Corriger les difficultés de manipulation observées en utilisation réelle.
- Optimiser les performances lorsque les mesures le justifient.

### F4 — Extension de la couverture fonctionnelle

Après fiabilisation des solides, ouvrir des lots indépendants :

- Coques.
- Poutres et connexions spécifiques.
- Extension des lois de matériaux.
- Extension des contacts et liaisons.
- Fonctionnalités avancées Engine.
- ALE et SPH.

L’ordre de ces extensions devra être défini avec Louis.

## 8. Consignes de collaboration

- Partir désormais de main.
- Créer une branche et une PR pour chaque lot significatif, sauf demande explicite contraire de Louis.
- Ne pas multiplier les PR pour des corrections mineures liées à un même lot.
- Prévenir Louis dès l’ouverture d’une PR.
- Maintenir les conventions de développement et les traductions.
- Actualiser le dossier collaboration.
- Préserver la compatibilité des fichiers .shm existants.
- Préserver la génération directe des deux fichiers .rad.
- Conserver RadEdit Legacy comme outil d’édition manuelle des cartes.
- Ne pas modifier le parcours CalculiX/PrePoMax sans nécessité.

Ce rapport est un état des lieux et une proposition de priorisation. Il ne constitue pas un ordre de développement de l’ensemble des fonctionnalités listées.

## 9. Références

- [PR 71](https://github.com/Louisu127/simulhub/pull/71) : familles solides et pyramides linéaires.
- [PR 75](https://github.com/Louisu127/simulhub/pull/75) : ergonomie et performances 3D.
- [PR 79](https://github.com/Louisu127/simulhub/pull/79) : transitions conformes hexaèdres/tétraèdres.
- [PR 80](https://github.com/Louisu127/simulhub/pull/80) : révolution complète des sections carrées.
- [PR 81](https://github.com/Louisu127/simulhub/pull/81) : vérification des matériaux et des CFG.
- [PR 82](https://github.com/Louisu127/simulhub/pull/82) à [84](https://github.com/Louisu127/simulhub/pull/84) : fiabilisation des tests.
- [PR 85](https://github.com/Louisu127/simulhub/pull/85) : intégration à main.
- [PR 86](https://github.com/Louisu127/simulhub/pull/86) : nettoyage du dépôt.

Documents de référence : [ROADMAP.md](../../collaboration/ROADMAP.md), [ELEMENTS.md](../../collaboration/ELEMENTS.md), [MATERIAUX.md](../../collaboration/MATERIAUX.md), [CONTACTS.md](../../collaboration/CONTACTS.md), [ENGINE.md](../../collaboration/ENGINE.md), [ERGONOMIE.md](../../collaboration/ERGONOMIE.md) et [JOURNAL.md](../../collaboration/JOURNAL.md).
