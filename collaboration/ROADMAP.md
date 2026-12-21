# Feuille de route commune

État relevé le 21 décembre 2026. Pour les lots sans responsable indiqué, l’affectation reste ouverte.

| Lot | Périmètre | État vérifié ou prochaine action |
| --- | --- | --- |
| M1 | Contrôles préalables, repère 3D, génération des deux .rad | Intégré au chantier, [PR 54](https://github.com/Louisu127/simulhub/pull/54) |
| M2 | Identité et réparation des sélections CAO | Intégré au chantier, [PR 55](https://github.com/Louisu127/simulhub/pull/55) |
| M3 | Rapprochement avec main et correctifs d’intégration | [PR 56](https://github.com/Louisu127/simulhub/pull/56) en brouillon. Ne pas fusionner. Cette branche ne suit pas automatiquement le chantier. |
| M4 | Conditions, chargements et repères | Repères cartésiens intégrés par la [PR 57](https://github.com/Louisu127/simulhub/pull/57). [Translations intégrées par la PR 58](https://github.com/Louisu127/simulhub/pull/58). [Rotations et moments sur RBODY](MOUVEMENTS.md) en revue (Codex). |
| M5 | Matériaux, propriétés, rupture | Comparer les paramètres LAW42 saisis et les champs écrits avec un modèle de référence. |
| M6 | Contacts et liaisons | Vérifier les rôles, surfaces, groupes et options des interfaces. |
| M7 | Paramétrage Engine | Étendre les contrôles de temps et de sorties. Examiner aussi la conversion TH sur Windows. |
| Mailleur | Révolution de deux secteurs STEP | [OG17 intégré](https://github.com/Louisu127/simulhub/pull/59), [OG18 intégré](https://github.com/Louisu127/simulhub/pull/60). Essai bureau Windows à faire. |
| M8 | Familles d’éléments | [C3D15 et C3D20 en revue](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/prismes-quadratiques). Contrôler les BRIC20 dégénérés dans le solveur. |
| Mailleur | Paramètres par pièce | [PR 63 en revue](https://github.com/Louisu127/simulhub/pull/63), conflits résolus avec la branche de chantier. Formats 6 (rotations) et 7 (maillage par pièce) compatibles. |
| M9 | Ergonomie et performances 3D | Tester les parcours usuels sur des assemblages représentatifs. |
| M10 | Études de démonstration modifiables | Reporté. Poutre en flexion, compression d’un élastomère, bille sur plaque, assemblage mécanique. |
| M11 | Essais de Louis et intégration | En attente de couverture fonctionnelle et de validation explicite de Louis après utilisation. |

## Avancement M5

[Profils de matériaux](../outils/RadEdit/rad_materiaux_format.md) en revue.
Contrôles automatisés sur les champs du Starter pour LAW2 en traction, LAW36,
LAW42 Mooney-Rivlin, BIQUAD et LAW70 avec Prony. Reste à vérifier les CFG réels
et les autres combinaisons de lois, de propriétés et de rupture.

## Décisions de Louis en vigueur

- Une PR par étape significative et information immédiate à son ouverture. Les ajouts du préprocesseur ciblent `gpt6/chantier-preprocesseur`.
- Aucune fusion vers `main` avant revue complète des fonctionnalités et feu vert explicite de Louis après utilisation. Le nombre de tests réussis ne vaut pas accord.
- Le bureau privilégie SimulHub → Starter et Engine natifs. CalculiX garde le parcours PrePoMax. L’édition manuelle des cartes passe par RadEdit Legacy.
- Les tests automatiques portent sur la traduction des saisies, la syntaxe, les unités, les références et la connectivité. Les six anciens cas de qualification ne constituent plus une condition de fusion. Les démonstrations et l’interprétation physique restent distinctes des contrôles du générateur.
- Avant M11, revoir avec Louis l’import CAO, le maillage, la modélisation 3D, les bibliothèques, les conditions, les chargements, la sauvegarde, la paire .rad, le pipeline et la couverture du solveur. Documenter les limites de chaque poste.
