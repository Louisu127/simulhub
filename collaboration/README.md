# Coordination SimulHub

Point de reprise commun aux personnes et aux IA qui travaillent sur SimulHub.

1. Lire [l’état du chantier](ROADMAP.md), [les conventions](CONVENTIONS.md) et les dernières entrées du [journal](JOURNAL.md).
2. Comparer les branches et consulter les [PR ouvertes](https://github.com/Louisu127/simulhub/pulls). Partir de `main` à jour : c'est la seule branche de développement permanente depuis le 22/12. La branche `deploiement` est écrite par GitHub Actions pour le serveur : ne pas y travailler, ne pas la supprimer.
3. Avant de modifier une zone commune, publier sur la branche du lot une entrée « en cours » avec responsable, base, fichiers concernés et dépendances. Vérifier les chevauchements avec les autres PR. Si deux lots modifient le même contrat, convenir du contrat avec Louis ou intégrer en premier le lot dont dépend l’autre.
4. À la fin du lot, actualiser la feuille de route et ajouter une entrée au journal avec les tests, les limites et la reprise. Donner le lien de la PR à Louis dès son ouverture.
5. Après fusion, vérifier la branche cible et le commit avant de marquer le lot intégré. Conserver les entrées des deux contributeurs en cas de conflit.

Git ne synchronise pas les conversations. Une modification locale reste invisible aux autres jusqu’à sa publication. Le journal décrit un état daté. GitHub fait foi pour les branches et les fusions, Louis pour les décisions produit.

## Guides par domaine

- [M16.1 — socle matériaux multiphysique](M16_MATERIAUX.md) : contrat de capacités, unités et limites.
- [Audit post-intégration du préprocesseur](../docs/historique/AUDIT_POST_INTEGRATION.md) : bilan M1–M9, travaux résiduels M8, dette fonctionnelle et proposition de fiabilisation (24/12/2026).
- [M9 — ergonomie, mesures et essais manuels](ERGONOMIE.md) : à lire avant de modifier les arbres, les fiches ou la vue 3D.
- [Matériaux, viscosités et rupture (M5)](MATERIAUX.md) : ce qui est vérifié sur les CFG réels, ce qui ne l’est pas.
- [Familles d’éléments et transitions (M8)](ELEMENTS.md) : couverture, limites, cas refusés.

## Modèle d’entrée à copier en tête du journal

- Date, auteur, lot et état
- Branche source → cible, commit de départ, PR ou lien de comparaison
- Objectif et fichiers partagés
- Décisions prises, changements de format ou d’API
- Tests exécutés, environnement, résultats, vérifications restantes
- Prochaine action, responsable si connu et dépendances

## Documents à conserver

- [Consignes de lots terminés](../docs/historique/README.md) (M6, M7, M8, M9)
- [Contexte et décisions du projet](../docs/contexte_projet.md)
- [Historique des versions](../docs/etat_versions.md)
- [Journal Claude](../docs/claude_journal_avancement.md)
- [Guide du préprocesseur](../docs/chantier_gpt6_preprocesseur.md)

Les documents historiques peuvent décrire un ancien pipeline. Inscrire ici les décisions qui les remplacent, avec la date et la portée.
