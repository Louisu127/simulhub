# M8 — Familles d'éléments (phase 1)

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

## Limites et prochaine phase

- Pyramides linéaires acceptées si Gmsh en produit. Pas de mode « pyramides
  uniquement ». Le blocage existant des transitions hexas/tétras entre
  volumes collés reste en place : tester Gmsh sur une vraie interface quadrangle/
  triangle et sa conformité, puis ouvrir ce cas. Le test mixte de phase 1
  contrôle des connectivités synthétiques ; il ne valide pas cette transition.
- Pyramides quadratiques, coques, poutres, ressorts et SPH : non modélisables
  nativement dans ce mailleur volumique. L'affichage éventuel d'une carte
  importée ne signifie pas que le préprocesseur peut la générer.
- Phase 2 après M6 : valider extraction des surfaces et compatibilité avec
  liaisons, contacts, historiques ; tester les transitions conformes Gmsh et
  les BRIC20 dégénérés au Starter. Décider ensuite avec Louis du périmètre des
  familles non volumiques (coques en particulier).
- Essais Windows, Qt et solveur réel non effectués dans la phase 1.
- Le parcours CalculiX/PrePoMax reste distinct. L'export .inp de SimulHub
  refuse une étude comprenant des pyramides, sans remplacer de fichier existant.
