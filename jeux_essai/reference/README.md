# Campagne de référence du préprocesseur — VR1 à VR5

VERSION : 1.0 (2026-12-21)

But : exercer **le même export natif que la page Modèle**, puis Starter,
Engine et `th_to_csv` avec les exécutables et l'environnement `openradioss`
de SimulHub. Les maillages analytiques évitent de mélanger les erreurs Gmsh
avec les erreurs du compositeur. Aucun `.inp`, aucune modification des
bibliothèques de l'utilisateur ni des études existantes, aucun changement
du rôle de RadEdit Legacy. Le catalogue CFG de RadEdit doit être installé.
Les matériaux et la recette de contact de référence sont construits en mémoire.

## Exécution sur le poste de simulation

Depuis la racine du dépôt, avec le Python portable de SimulHub :

```bat
"WPy64-313130\python\python.exe" jeux_essai\reference\lancer.py --sortie validations_radioss
```

Adapter le chemin de Python si nécessaire. Options :

- `--cas traction quadratique` : sélection de cas (par défaut : les six).
- `--config chemin\hub_config.ini` : configuration SimulHub, surcharge locale comprise.
- `--rad-config chemin\rad_config.ini` : configuration RadEdit, sinon celle habituelle.
- `--timeout 300` : délai maximum en secondes **pour chaque outil**.
- `--generation-seule` : générer les deux `.rad` sans exécuter le solveur ;
  le statut `genere_non_valide` est délibérément différent d'une réussite physique.

Une nouvelle campagne est créée sous `--sortie` à chaque exécution. Dans chaque
cas : les deux fichiers `.rad`, les listings créés par le solveur, les consoles
`.log`, le T01 et le CSV s'ils existent, puis `rapport.json`. Le rapport de
campagne rassemble les statuts, commandes, durées, empreintes SHA-256 des
fichiers d'entrée, diagnostics et valeurs mesurées. Aucun résultat antérieur
ne peut servir de preuve de réussite. `reussi` exige retournement sans erreur,
fin normale explicite dans les deux listings, historique complet et mesures
conformes. `avertissements` exige une revue humaine et donne un code non nul à
la campagne, comme `echec`. Les cas restants sont exécutés après un échec.

## Modèles et critères physiques initiaux

Unités : Mg, mm, s ; contraintes MPa, forces N. Bloc élastique de section
4 mm² et longueur 10 mm, E = 210 GPa, nu = 0,3 ; les conditions d'appui
suppriment les mouvements rigides sans empêcher la contraction latérale.
Les rampes lentes occupent 80 % du temps de calcul. Dans les 10 derniers %,
les critères sont vérifiés sur **tous** les échantillons, et les forces de
réaction nodales sont sommées avant de prendre le module.

| Cas | Fonctionnalités exercées | Résultat nominal / critère initial |
|---|---|---|
| `traction` | BRICK, matériau élastique, sélection de face, force distribuée par aire, TH | 840 N au total ; déplacement axial +0,01 mm (±3 %) ; module de réaction 840 N (±5 %) |
| `compression` | Charge en déplacement imposé, BCS, TH | déplacement -0,01 mm (±3 %) ; réaction 840 N (±5 %) |
| `quadratique` | BRIC20, propriété associée, groupes de face incluant les milieux d'arêtes | même compression et réaction, 8 nœuds par face |
| `rigide` | Point de référence, RBODY, mouvement et guidage au point | déplacement de chaque nœud et de la référence +0,1 mm (±0,001 mm) |
| `contact` | Deux BRICK indépendants, recette TYPE19 composée sur les peaux, écart initial 0,15 mm, gap min 0,05 mm | déplacement imposé -0,17 mm ; face mobile au voisinage du contact, sans traversée supérieure à 0,005 mm ; réaction transmise entre 1 et 10⁶ N (contrôle de fonctionnement, pas de loi de contact quantitative) |
| `hyperelastique` | LAW42 Ogden / Mooney-Rivlin, C10 = 0,5 MPa, C01 = 0,2 MPa, nu = 0,495 | allongement de 10 % ; réaction estimée à partir de la traction nominale incompressible, tolérance initiale ±12 % |

Le calcul élastique utilise F = EA·u/L. Le modèle hyperélastique utilise la
limite incompressible F = 2A(C10+C01/lambda)(lambda-lambda^-2), lambda = 1,1 ;
la compressibilité et l'intégration peuvent expliquer des écarts. Le cas
contact est un test fonctionnel de transmission, pas une validation complète
de la formulation, du frottement ni de l'érosion. Le cas référence rigide
contrôle le déplacement et non la distribution des efforts.

## Vérifications et limites

```bat
"WPy64-313130\python\python.exe" -m pytest tests\test_hub_cas_reference.py tests\test_hub_diagnostics_gui.py tests\test_hub_export_rad.py tests\test_hub_preflight.py tests\test_hub_force_distribuee.py tests\test_hub_repere_3d.py
```

Les tests Python utilisent les gabarits de cartes déjà relevés sur les CFG
de RadEdit et des processus Python fictifs qui testent les échecs et le
protocole d'exécution. Ils ne constituent pas une validation solveur.
Les tolérances, le format exact des colonnes exportées par `th_to_csv` et
les marqueurs de fin normale demandent une première exécution réelle sur
les versions installées d'OpenRADIOSS / OpenCourant. Une colonne manquante,
ambiguë ou un format inconnu produit un échec explicite, jamais une réussite.
Le contrôle TH suppose un CSV à virgules et une colonne `time` ; les colonnes
nodales identifient le nœud et DZ ou REACZ. Il faudra étendre les libellés
si l'un des convertisseurs réels émet une autre nomenclature.

Dans SimulHub, la zone contenant un listing Starter ou Engine propose
**Diagnostic solveur**. Lire la synthèse, le détail des IDs et les lignes du
listing. La fin normale n'implique pas que la physique soit correcte. Le
statut manuel de la phase reste inchangé. Le listing original est toujours
consultable dans l'éditeur.

Références format : [TH/NODE](https://2025.help.altair.com/2025/hwsolvers/rad/topics/solvers/rad/th_node_starter_r.htm),
[INTER/TYPE19](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/inter_type19_starter_r.htm).
