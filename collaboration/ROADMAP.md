# Feuille de route commune

État relevé le 24 décembre 2026. Pour les lots sans responsable indiqué, l’affectation reste ouverte.

| Lot | Périmètre | État vérifié ou prochaine action |
| --- | --- | --- |
| M1 | Contrôles préalables, repère 3D, génération des deux .rad | Intégré au chantier, [PR 54](https://github.com/Louisu127/simulhub/pull/54) |
| M2 | Identité et réparation des sélections CAO | Intégré au chantier, [PR 55](https://github.com/Louisu127/simulhub/pull/55). Validé par Louis sous Windows (24/12). |
| M3 | Rapprochement avec main et correctifs d’intégration | Chantier intégré à `main` le 22/12 à la demande de Louis, avec les correctifs de la [PR 56](https://github.com/Louisu127/simulhub/pull/56). |
| M4 | Conditions, chargements et repères | Repères cartésiens intégrés par la [PR 57](https://github.com/Louisu127/simulhub/pull/57). [Translations intégrées par la PR 58](https://github.com/Louisu127/simulhub/pull/58). [PR 62 rotations et moments sur RBODY](https://github.com/Louisu127/simulhub/pull/62) intégrée. Trièdres visibles et repères définis par O, X, Y à la demande de Louis ([PR 91](https://github.com/Louisu127/simulhub/pull/91), [PR 92](https://github.com/Louisu127/simulhub/pull/92)). Vérifié par Louis sous Windows (24/12), sauf les rotations, reportées avec les liaisons (elles demandent un /RBODY). |
| M5 | Matériaux, propriétés, rupture | [PR 64 profils intégrée](https://github.com/Louisu127/simulhub/pull/64). [PR 65 contrôle préalable intégrée](https://github.com/Louisu127/simulhub/pull/65) ; CFG réels, unités et combinaisons vérifiés par Claude à la demande de Louis (22/12), en revue. [Couverture et limites](MATERIAUX.md). Starter réel passé par Louis le 24/12 : 32 combinaisons, 0 erreur. LAW97 (JWLB, explosif réactif, schéma 0.9) ajoutée le 01/01 : composition vérifiée sur les CFG réels 2025/2026 ; Starter **et** Engine réels passés le 01/01 (cube + deck 2 briques, détonation et conversion d'énergie correctes), voir [MATERIAUX.md](MATERIAUX.md) ([PR 113](https://github.com/Louisu127/simulhub/pull/113) en revue, essais Louis attendus). |
| M6 | Contacts et liaisons | [PR 68 intégrée](https://github.com/Louisu127/simulhub/pull/68). Rôles sur sélections nommées, contrôles à blanc, recette proposée depuis le catalogue, nœuds partagés. [Couverture et limites](CONTACTS.md). [Finalisation M6 confiée à Claude](../docs/historique/M6_FINALISATION.md) : contacts par type intégrés, [PR 70](https://github.com/Louisu127/simulhub/pull/70) ; articulations, ressorts, contrôles de cumul et de jeu intégrés ([PR 72](https://github.com/Louisu127/simulhub/pull/72)). Exclusions de cartes acceptées par Louis pour l’instant (22/12). Fonctionnellement terminé. Partie contacts parcourue par Louis sous Windows le 24/12, aucun défaut signalé ; listing du Starter non relu. **Liaisons (/RBODY, articulations, ressorts) : essais reportés par Louis (24/12), non validées.** |
| M7 | Paramétrage Engine | PR 67 et [PR 69](https://github.com/Louisu127/simulhub/pull/69) intégrées : AMS, historiques solides/contacts, sections de mesure. Fichiers .rad générés sous Windows et relus par Louis (24/12) : corrects à la lecture. **Aucun calcul lancé avec ces réglages** ; Starter, Engine et courbes en attente. Autres fonctions Engine reportées après main et fiabilisation physique. |
| Mailleur | Révolution de deux secteurs STEP | [OG17 intégré](https://github.com/Louisu127/simulhub/pull/59), [OG18 intégré](https://github.com/Louisu127/simulhub/pull/60). Essayé par Louis sous Windows le 24/12, sans défaut signalé. |
| M8 | Familles d’éléments | [PR 61 C3D15 et C3D20 intégrée](https://github.com/Louisu127/simulhub/pull/61). Phase 1 intégrée ([PR 71](https://github.com/Louisu127/simulhub/pull/71)) : pyramides linéaires natives, [audit des familles et limites](ELEMENTS.md). Phase 2 reprise par Claude à la demande de Louis (22/12), intégrée ([PR 79](https://github.com/Louisu127/simulhub/pull/79)) : transitions hexas/tétras entre pièces collées, interactions contrôlées. Cas `M8_transition` calculé par Louis sous Windows (24/12), Starter et Engine sans erreur, valeurs conformes. Création de ce type de maillage dans SimulHub essayée sous Windows (24/12), sans défaut signalé. Décision de Louis (22/12) : M8 se limite aux solides, les coques feront un lot à part après la fiabilisation. |
| Mailleur | Paramètres par pièce | [PR 63 intégrée](https://github.com/Louisu127/simulhub/pull/63). [PR 66 correctif autonomie intégrée](https://github.com/Louisu127/simulhub/pull/66) : migration automatique des tailles par pièce, raffinements prioritaires, tailles de balayage locales. Essayé par Louis sous Windows le 24/12, sans défaut signalé ; formats 6 et 7 compatibles. |
| M9 | Ergonomie et performances 3D | [PR 75 intégrée](https://github.com/Louisu127/simulhub/pull/75). [Changements, mesures, limites et essais manuels](ERGONOMIE.md), [mission et contrats M8/M9](../docs/historique/M9_M8.md). Validé par Louis sous Windows (24/12). Annuler / rétablir non couvert. |
| M10 | Études de démonstration modifiables | **Terminé, clos par Louis le 25/12** : six études livrées et acceptées par lui, résultats dans le [guide](../docs/demonstrations.md). Demandé le 24/12. [Poutre en flexion](../docs/demonstrations.md) livrée, acceptée par Louis (24/12). Bille sur plaque acceptée par Louis (24/12). Les études se lancent sans import après une installation neuve. [Compression d’un élastomère](../docs/demonstrations.md) acceptée par Louis (25/12). Assemblage mécanique (levier, pivot /PROP/TYPE45 et contact) calculé par Louis (25/12), conforme à l’équilibre statique. Traction jusqu’à rupture (éprouvette et 42CrMo4 de Louis) calculée par Louis (25/12), rupture obtenue. Écrasement de tube (auto-contact, énergie absorbée) calculé par Louis (25/12), conforme, tube en Isolid 17. Non montrés par une démo : pression, gravité, ressorts, vitesses et rotations imposées, repères locaux, BRIC20, mousses, AMS. Reste, à la prochaine release : ouvrir les démos après une installation neuve. |
| M11 | Essais de Louis et intégration | Intégration à `main` faite avant les essais, à la demande de Louis (22/12). Essais Windows de Louis faits le 24/12 pour M2, M4, M5 (Starter), M6 (contacts), M8, M9 et le mailleur. Restent les calculs de M7, un calcul Engine de M5, et les liaisons avec leurs rotations (reportées). |
| Axisymétrique | Modèles 2D de révolution | Demandé par Louis le 24/12, **pas commencé**. Date et numéro de lot à fixer avec Louis ; proposition : après la fiabilisation, comme les coques. [Périmètre et points à vérifier](#modélisation-axisymétrique-à-planifier). |
| Explosifs / charge creuse | LAW97, `/DFS`, LAW51 ALE, TYPE18, démo charge creuse 3D quart | **Lot 0 (maquettes de faisabilité) terminé le 01/01, à essayer par Louis** ; LAW97 fusionnée via la [PR 113](https://github.com/Louisu127/simulhub/pull/113). Feuille de route lots 0–6, décisions et chiffres : [EXPLOSIFS.md](EXPLOSIFS.md), [PR 114](https://github.com/Louisu127/simulhub/pull/114). |

## Chantier explosifs et charge creuse

Objectif final validé avec Louis : une charge creuse en **3D quart de modèle**
(air + TNT + liner cuivre + cible acier), sans passer par l'axisymétrique 2D.
Le chemin retenu est **LAW51 Iform 12** (LAW5 JWL comme sous-matériau
explosif, LAW4 pour les métaux avec EOS polynomial, LAW6 pour l'air avec EOS
ideal-gas), domaine Euler `/PROP/SOLID Iale=2`, détonations `/DFS`, et
`/INTER/TYPE18` pour les structures lagrangiennes. LAW97 reste la loi
explosive des modèles lagrangiens mono-matériau.

Le **lot 0 de maquettes manuscrites** (cylindre d'expansion, plaque soufflée
TYPE18, mini charge creuse 4 phases) passe Starter et Engine le 01/01/2027
sur l'installation OpenCourant 2026 ; les maquettes, scripts de mesure, CSV et
la note de décision sont dans [EXPLOSIFS.md](EXPLOSIFS.md) et
[explosifs/maquettes/](explosifs/maquettes/).

Avancement au 02/01/2027 : lots 1 (`/DFS` cœur PR 115 + UI PR 116) et 2
(matériaux/EOS/LAW51, PR 117 pour le 2a, 2b en cours) terminés ou en PR vers
`chantier_reac` ; détails et formats validés dans [EXPLOSIFS.md](EXPLOSIFS.md).
**Décision maillage ALE/Euler (Louis, 02/01)** : les domaines Euler seront
maillés avec **Gmsh dans le pré-processeur**, via l'existant
`mailleur/ouvrier_gmsh.py` (processus séparé) ; c'est le **sous-lot 3a**
(grille boîte + groupes de régions), avant les cartes ALE du lot 3b, avec
extension conique pour le lot 5.

## Avancement M5

[Profils de matériaux](../outils/RadEdit/rad_materiaux_format.md) intégrés.
Le lot de contrôle préalable compose les cartes matériaux à blanc avec le catalogue
et les unités du Starter ; les erreurs sont nommées par affectation.
Contrôles automatisés sur les champs du Starter pour LAW2 en traction, LAW36,
LAW42 Mooney-Rivlin, BIQUAD et LAW70 avec Prony. Les 32 combinaisons de loi, viscosité
et rupture sont relues sur les CFG réels, unités comprises : [détails](MATERIAUX.md).
Starter réel : 0 erreur, 9 avertissements expliqués (24/12). Restent un calcul Engine et la validation de Louis.

LAW97 (JWLB, explosif réactif) : schéma 0.9, type `explosif`, seule la masse volumique obligatoire. Composition vérifiée sur les CFG réels 2025 et 2026 ; Starter et Engine réels passés le 01/01 sur des cas à briques (`/PROP/SOLID` + `/DFS/DETPOINT`), sous-objets (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`, `/EULER`, `/EOS`) non écrits. Les maquettes ALE LAW51 et le couplage TYPE18 sont traités dans le [chantier explosifs](EXPLOSIFS.md) (lots 0–6).

## Modélisation axisymétrique (à planifier)

But : calculer une pièce de révolution, chargée dans l’axe, sur sa seule demi-section.
Aujourd’hui SimulHub ne produit que des solides 3D ; une telle pièce se traite par un secteur avec des plans de symétrie.

Ce que demande Radioss, d’après l’aide Altair ([/ANALY](https://2021.help.altair.com/2021.2/hwsolvers/rad/topics/solvers/rad/analy_starter_r.htm), [/QUAD](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/quad_starter_r.htm)) :

- `N2D3D = 1` dans /ANALY, pour tout le modèle : pas de mélange avec des solides 3D.
- Des /QUAD (ou /TRIA) dans le plan YZ, normale vers +X. Y est le rayon, Z l’axe de révolution ; le maillage ne traverse jamais Y = 0.

Travaux à prévoir :

1. Géométrie : obtenir la demi-section (surface plane du STEP ou coupe du solide) et la placer dans le plan YZ.
2. Maillage : mailler des surfaces planes, avec l’orientation imposée. Le mailleur ne garde aujourd’hui que des volumes.
3. Modèle : sélections sur des arêtes, conditions et chargements limités à Y et Z, enregistrement dans le .shm.
4. Export : /ANALY, /QUAD, /TRIA et une propriété solide compatible ; refus clair des fonctions 3D.
5. Résultats : affichage de la section, puis éventuellement de sa révolution.

À vérifier avant de coder, sur les CFG réels et par un petit calcul :

- **Contacts, principal risque.** Les recettes 3D (TYPE7, TYPE25) ne semblent pas réutilisables : un [échange du forum Altair](https://community.altair.com/discussion/64011/whats-the-equivalent-general-type-of-contact-for-axis-symmetric-analysis-in-radioss) signale TYPE7 refusé en 2D et conseille TYPE5. Le cas de TYPE25 n’est pas documenté dans les pages lues.
- Lois de matériaux et critères de rupture acceptés en 2D.
- Lecture des forces et des masses : révolution complète ou par radian.
- Conversion des résultats 2D en VTKHDF.

Limites de la méthode : ni flexion, ni chargement hors de l’axe, ni flambement ou fissuration non axisymétriques.
Cas d’essai proposé : la bille sur plaque de M10, comparée au quart de modèle 3D et à la théorie de Hertz.

## Décisions de Louis en vigueur

- 22/12 : les 13 cartes /INTER sans proposition automatique (voir [CONTACTS.md](CONTACTS.md)) sont exclues pour l’instant. À terme, simuler des matières explosives : prévoir les contacts fluides et les maillages ALE.
- Une PR par étape significative et information immédiate à son ouverture. Depuis la fusion du chantier (22/12), les PR ciblent `main`, seule branche de développement permanente ; `deploiement` reste réservée au serveur.
- 22/12, 23 h 23 UTC : Louis demande de fusionner le chantier dans `main` pour faire ses essais pratiques dans SimulHub. Cette décision remplace, pour cette fusion, la règle suivante. Elle ne vaut pas validation des fonctionnalités.
- Aucune fusion vers `main` avant revue complète des fonctionnalités et feu vert explicite de Louis après utilisation. Le nombre de tests réussis ne vaut pas accord.
- Le bureau privilégie SimulHub → Starter et Engine natifs. CalculiX garde le parcours PrePoMax. L’édition manuelle des cartes passe par RadEdit Legacy.
- Les tests automatiques portent sur la traduction des saisies, la syntaxe, les unités, les références et la connectivité. Les six anciens cas de qualification ne constituent plus une condition de fusion. Les démonstrations et l’interprétation physique restent distinctes des contrôles du générateur.
- Avant M11, revoir avec Louis l’import CAO, le maillage, la modélisation 3D, les bibliothèques, les conditions, les chargements, la sauvegarde, la paire .rad, le pipeline et la couverture du solveur. Documenter les limites de chaque poste.

- 26/12 : abandon du chantier multiphysique sur branche longue. Lot indépendant « cartes préremplies » vers `main`, classification commune validée par Louis. Première étape : catalogue documentaire JSON autonome, tous types stockables sans interprétation du texte ; raccordements initiaux pour matériaux élastiques LAW1 et propriétés solides standard, import par les fiches existantes ([guide et couverture](../docs/cartes_preremplies.md)), en revue dans la [PR 112](https://github.com/Louisu127/simulhub/pull/112). Les autres familles restent à étudier pour l'affectation automatique.
- 01/01 : LAW97 (JWLB) ajoutée aux matériaux pour pouvoir programmer la détonation d’un matériau. Type `explosif` (« Explosif (matériau réactif) »), seule la masse volumique obligatoire, tout le reste facultatif ; sous-objets, viscosité et rupture non pris en charge.
