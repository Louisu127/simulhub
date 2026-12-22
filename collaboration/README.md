# Coordination SimulHub

Point de reprise commun aux personnes et aux IA qui travaillent sur SimulHub.

1. Lire [l’état du chantier](ROADMAP.md), [les conventions](CONVENTIONS.md) et les dernières entrées du [journal](JOURNAL.md).
2. Comparer les branches et consulter les [PR ouvertes](https://github.com/Louisu127/simulhub/pulls). Si ce dossier est absent ou ancien sur la branche locale, consulter [la branche de chantier](https://github.com/Louisu127/simulhub/tree/gpt6/chantier-preprocesseur/collaboration) et la PR du lot en cours.
3. Avant de modifier une zone commune, publier sur la branche du lot une entrée « en cours » avec responsable, base, fichiers concernés et dépendances. Vérifier les chevauchements avec les autres PR. Si deux lots modifient le même contrat, convenir du contrat avec Louis ou intégrer en premier le lot dont dépend l’autre.
4. À la fin du lot, actualiser la feuille de route et ajouter une entrée au journal avec les tests, les limites et la reprise. Donner le lien de la PR à Louis dès son ouverture.
5. Après fusion, vérifier la branche cible et le commit avant de marquer le lot intégré. Conserver les entrées des deux contributeurs en cas de conflit.

Git ne synchronise pas les conversations. Une modification locale reste invisible aux autres jusqu’à sa publication. Le journal décrit un état daté. GitHub fait foi pour les branches et les fusions, Louis pour les décisions produit.

## Répartition actuelle

- [M9 — ergonomie, mesures et essais manuels](ERGONOMIE.md) : à lire avant de modifier les arbres, les fiches ou la vue 3D.
- [Matériaux, viscosités et rupture (M5)](MATERIAUX.md) : ce qui est vérifié sur les CFG réels, ce qui ne l’est pas.
- [Familles d’éléments et transitions (M8)](ELEMENTS.md) : couverture, limites, cas refusés.
- [Travail parallèle M8 / M9 — mission Claude](M9_M8.md) : ergonomie et performances 3D, périmètre et contrats avec Codex (familles d’éléments).
- [Finalisation M6 — instructions Claude](M6_FINALISATION.md) : périmètre complet, priorités, contrats M7, tests et critères de clôture.
- [Travail parallèle M6 / M7](M6_M7.md) : mission de Claude (contacts et liaisons), mission de Codex (Engine), contrats communs et critères de livraison. À lire avant de commencer l’un des deux lots.

## Modèle d’entrée à copier en tête du journal

- Date, auteur, lot et état
- Branche source → cible, commit de départ, PR ou lien de comparaison
- Objectif et fichiers partagés
- Décisions prises, changements de format ou d’API
- Tests exécutés, environnement, résultats, vérifications restantes
- Prochaine action, responsable si connu et dépendances

## Documents à conserver

- [Contexte et décisions du projet](../docs/contexte_projet.md)
- [Historique des versions](../docs/etat_versions.md)
- [Journal Claude](../docs/claude_journal_avancement.md)
- [Guide du préprocesseur](../docs/chantier_gpt6_preprocesseur.md)

Les documents historiques peuvent décrire un ancien pipeline. Inscrire ici les décisions qui les remplacent, avec la date et la portée.
