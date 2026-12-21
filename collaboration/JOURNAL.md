# Journal de reprise partagé

## 2026-12-21 — Codex — Maillage par pièce — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/prismes-quadratiques...gpt6/maillage-par-piece). Base `283b019` (PR 61), intégration après la PR 61.
- Fiche par volume dans hub_gui_geometrie, réglages et identités .shm, exécution Gmsh, tests, catalogue. Préserver les interfaces communes des pièces collées.

- Maillage → Pièces → choisir un volume. Taille, taille mini, ordre et courbures sont propres à ce volume. Les pièces nouvelles utilisent leur diagonale. Les anciennes études recopient leurs valeurs dans chaque fiche. Le balayage automatique utilise la taille de sa pièce.
- Enregistrement au format 7 par identité CAO. Le format 6 est réservé à la PR 62, encore indépendante. Lors du rapprochement conserver les deux migrations, les deux entrées du journal et les ajouts des deux catalogues. Cette branche seule ne lit pas le format 6.
- Les pièces en contact restent indépendantes, y compris pour l’ordre. Les pièces collées partagent les nœuds, le même ordre et les couches compatibles. Le plus fin des réglages s’applique sur la frontière commune. Réimport par composante, temps à mesurer sur les gros assemblages.
- Linux, Gmsh 5.0.0, Qt hors écran. 125 tests et 24 sous-tests réussis (géométrie, maillage CAO, modèle, identités, export, contrôles et force distribuée). Test de clic réel exclu après plantage VTK hors écran. Catalogue anglais contrôlé sur les fichiers modifiés.
- Essai sur l’assemblage transmis avec trois tailles et deux ordres, trois collages conservés, export natif et conversion INP2RAD concordants. Aucun fichier utilisateur publié. Vérifier le bureau Windows et le clic 3D.

## 2026-12-21 — Codex — M8, prismes quadratiques — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/prismes-quadratiques). Départ `d32badd` après PR 60, cible `gpt6/chantier-preprocesseur`.
- Ouvrier Gmsh, connectivité, propriétés, charges, export natif et tests. Reprise à l’identique du lecteur, du convertisseur et des tests de la PR 45. Pas de modification du .shm.
- Sous Linux avec Gmsh 5.0.0, reproduction de l’erreur Prism 15 au second ordre. Vérification sur les fichiers transmis, aux deux ordres, sans publier les fichiers. Collages conservés, deux révolutions complètes. Connectivité relue identique entre export natif et INP2RAD. Essais de génération avec matériau provisoire, sans exécution du solveur.
- 110 tests réussis, 24 sous-tests, 5 ignorés (PySide6 et exemples absents), 26 écartés. Reste à essayer sous Windows et à contrôler le traitement des BRIC20 dégénérés par le solveur.

## 2026-12-21 — Codex — Révolution, profils collés — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/revolution-grand-secteur). Départ `9e86fd0`, cible `gpt6/chantier-preprocesseur`.
- Suite de la PR 59 intégrée. Ouvrier Gmsh et tests de géométrie. Le STEP transmis confirme des quarts de tour collés. Balayer les profils ensemble puis partager les nœuds dans hub_maillage_cao.

- OG18. Les secteurs collés sont balayés ensemble puis fermés avec les mêmes nœuds. Les couches imposées doivent être compatibles. Le groupe doit avoir un axe et un angle communs. Format .shm inchangé.
- Linux, Gmsh 5.0.0, Python 3.12. Reproduction sur le STEP et les réglages transmis avant modification. Après correction, fermeture des deux volumes, interfaces conformes, aucun doublon. Vérifié avec les quatre choix de coupes et plusieurs tailles. Aucune donnée utilisateur dans le dépôt.
- 45 tests réussis dans test_hub_maillage_cao et test_hub_geometrie, 23 tests graphiques exclus. Test synthétique de tubes partiellement collés. Reste à vérifier dans le bureau Windows. Le nom de branche vient de l’hypothèse initiale écartée, les secteurs de 270° restent hors de ce lot.

## 2026-12-21 — Codex — Mailleur, révolution — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/correctif-revolution). Départ `7ea1fb6`, cible `gpt6/chantier-preprocesseur`.
- Correction du repli en tétraèdres sur deux secteurs STEP. Ouvrier Gmsh, tests et suivi partagé. Dépend du balayage M6b.

- OG17, révolution explicite OCC si la détection automatique échoue. Une coupe plane par solide, sans collage, correspondance des faces contrôlée. Pas de changement du .shm.
- Linux, Gmsh 5.0.0, Python 3.12. Deux régressions reproduites avant correction. Après correction, 44 tests réussis dans test_hub_maillage_cao et test_hub_geometrie avec le filtre « not onglet and not page and not vue and not edition_volumique ». Les 23 tests graphiques sont exclus, le paquet bureau est absent de la copie de test.
- À vérifier sous Windows avec le STEP original. Choisir une face de coupe par pièce dans la même révolution, activer le tour complet et contrôler les deux volumes. Des prismes sont attendus le long de l’axe.

## 2026-12-21 — Codex — M4, mouvements imposés — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/mouvements-imposes). Départ `db2c2a0`, cible `gpt6/chantier-preprocesseur`.
- Accélération imposée et périodes d’activation des mouvements en translation. Fichiers partagés dans mailleur (hub_calcul, hub_export_rad, hub_fichier_modele), bureau (hub_gui_calcul, hub_gui_edition_cao), catalogue anglais et tests. Dépend des repères de la PR 57.
- [Couverture et parcours manuel](MOUVEMENTS.md). Format 5 pour IMPACC ou les périodes explicites. Les périodes ne décalent pas la courbe.
- Linux, Python 3.12, Qt hors écran, 14 fichiers ciblés. 202 tests réussis dont 12 nouveaux et 68 sous-tests réussis. Un avertissement de dépréciation anyio. Catalogue anglais vérifié. Le test de reproductibilité couvre les six familles natives.
- Reprise proposée pour Codex après revue. Vérifier les degrés de liberté des points de référence avant de proposer des rotations ou des moments. Essais Windows et solveur réel en attente.

## 2026-12-21 — Codex — M4, repères fixes — intégré par la [PR 57](https://github.com/Louisu127/simulhub/pull/57) dans db2c2a0

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/reperes-locaux). Départ `74fd6ff`, cible `gpt6/chantier-preprocesseur`. M3 reste dans la PR 56. Seuls ses ajustements des tests de géométrie, de force distribuée et du bilan préalable sont repris ici.
- Zones partagées : sérialisation .shm, conditions et chargements, export natif, compositeur de conditions RadEdit, affichage 3D et catalogue anglais. Consulter [le parcours de vérification](REPERES.md) pour les choix et limites. Pas de nouvelle saisie manuelle de cartes.
- Les documents de coordination et les points d’entrée AGENTS.md et CLAUDE.md sont ajoutés sur la branche de ce lot. Les autres branches doivent lire ces documents sur GitHub tant qu’elles ne les incorporent pas.
- Vérification sous Linux avec Python 3.12 et Qt hors écran sur la base de ce lot. Les 13 fichiers de tests ciblés donnent 190 tests réussis, dont 15 nouveaux, et 68 sous-tests réussis. Un avertissement de dépréciation anyio. Catalogue anglais vérifié. Aucun calcul solveur lancé pour ce lot.
- Reprise proposée : vérifier la lisibilité de l’éditeur sur Windows et les cartes produites avec le Starter réel. Recenser les conditions et chargements restant à couvrir avant de déclarer M4 complet.

## 2026-12-21 — État hérité

- Les PR 54 et 55 sont fusionnées sur la branche de chantier. La PR 56 vers main reste gelée. Toute nouvelle intégration doit reprendre les lots suivants et contrôler les éventuels conflits avec main.
- Campagne utilisateur précédente : six fins normales Starter et Engine, échec de conversion TH sous Windows. Des écarts sur le cas quadratique et le cas hyperélastique restent à investiguer. La cause n’est pas établie.
- Le périmètre a changé après la PR 56. Les modèles de démonstration sont reportés et aucune validation physique automatique n’est exigée. Les critères de conformité des fichiers restent applicables.
