# M8 — Familles d'éléments

Version 2.0 (2026-12-22, Claude : phase 2, transitions hexas / tétras) ; phase 1 par Codex (PR 71).

## Inventaire de la couverture

Les types ci-dessous désignent la connectivité interne du mailleur, pas des
formulations de matériau. Gmsh choisit les éléments lors du maillage du volume ;
les propriétés s'affectent ensuite à une pièce. L'export natif n'utilise pas inp2rad.

| Famille | Nœuds | Gmsh | Starter | Vue volumique | Export .inp historique |
| --- | ---: | ---: | --- | --- | --- |
| Tétraèdre linéaire | 4 | 4 | /TETRA4 | VTK_TETRA | C3D4 |
| Pyramide linéaire | 5 | 7 | /BRICK dégénéré | VTK_PYRAMID | Refus explicite |
| Prisme linéaire | 6 | 6 | /BRICK dégénéré | VTK_WEDGE | C3D6 |
| Hexaèdre linéaire | 8 | 5 | /BRICK | VTK_HEXAHEDRON | C3D8 |
| Tétraèdre quadratique | 10 | 11 | /TETRA10 | VTK_QUADRATIC_TETRA | C3D10 |
| Prisme quadratique | 15 | 18 | /BRIC20 dégénéré | VTK_QUADRATIC_WEDGE | C3D15 |
| Hexaèdre quadratique | 20 | 17 | /BRIC20 | VTK_QUADRATIC_HEXAHEDRON | C3D20 |

La pyramide est une connectivité de cinq nœuds distincts dans le .npz, dans
la vue 3D et dans les sélections. Seule la carte /BRICK répète le sommet
quatre fois : N1 N2 N3 N4 N5 N5 N5 N5. Le lecteur RAD reconstruit la pyramide
pour cette convention ; il sait aussi lire une carte C3D5 provenant d'un .inp
externe. Voir la [référence /BRICK](https://2025.help.altair.com/2025.1/hwsolvers/rad/topics/solvers/rad/brick_starter_r.htm)
et [éléments solides](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/solid_elements_r.htm).
Radioss recommande de limiter les éléments dégénérés : être accepté par le
générateur ne garantit ni la qualité du maillage ni la précision numérique.

Une pièce pyramidale/linéaire mixte utilise les choix /PROP/SOLID existants,
sans changer une formulation existante ; automatique conserve Isolid 24
comme pour les autres BRICK. Les incompatibilités BRIC20 dans une même pièce
restent refusées. Le choix de la formulation appropriée et les essais réels
restent nécessaires. Aucun changement de format .shm ou .npz ; une ancienne
version de SimulHub rejettera toutefois un .npz contenant le nouveau type.

## Transition hexas / tétras (phase 2)

Deux pièces **collées**, l'une balayée en hexas, l'autre en tétraèdres : Gmsh pose
une pyramide sur chaque quadrangle de l'interface, dans la pièce en tétraèdres.
Les nœuds restent communs, aucune carte de liaison n'est écrite. Règle OG19 de
`mailleur/ouvrier_gmsh.py`.

- Une passe d'optimisation suit le maillage, et la taille des tétraèdres part de
  celle de l'interface. Sans cela, le minSICN tombait à 0,015 sur deux blocs simples ;
  il est de 0,20 au moins sur les blocs essayés (rapports de taille de 1/3 à 3).
- La pièce en tétraèdres contient alors des C3D4 et des C3D5. Elle garde une seule
  propriété : Isolid s'applique aux pyramides, Itetra4 aux tétraèdres.
- Contrôlé avec Gmsh 5.0.0 : aucune fente, volume exact, faces collées lues des deux
  côtés, peau fermée, pression, force répartie, corps rigide, /TH/BRIC et relecture
  des deux .rad.

### Cas refusés ou limités

| Cas | Comportement | Que faire |
| --- | --- | --- |
| Second ordre | Refusé : pas de pyramide à 13 nœuds dans RADIOSS | Linéaire, ou hexas des deux côtés, ou contact collé |
| Révolution complète collée à des tétras | Refusé : seule la pièce balayée serait recopiée | Décocher le tour complet, ou balayer les deux |
| Face collée plus petite que la face de la pièce à balayer | La grande pièce reste en tétras, avertissement | Contact collé (/INTER/TYPE2) |
| Départ choisi sur une face collée | La ligne balaie les deux pièces qui la partagent | Choisir la face opposée |
| Export .inp (CalculiX) | Refusé avec des pyramides | Génération native |

## Reste à vérifier

- Starter et Engine réels sur des pyramides, et sur des BRIC20 dégénérés (C3D15).
- Fiche et vue 3D sous Windows.

## Hors du lot

Pyramides quadratiques, coques, poutres et SPH ne sont pas produits par le mailleur.
Afficher une carte importée ne veut pas dire que le préprocesseur sait la générer.
Décision de Louis (22/12) : les coques feront un lot à part, après la fiabilisation. À prévoir : une surface moyenne, une épaisseur par
pièce, /SHELL et /SH3N, /PROP/SHELL, et des contacts qui tiennent compte de l'épaisseur.
