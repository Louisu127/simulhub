# Jeu d'essai des vues 3D — version 1.0 (2026-12-14)

`Impact.vtkhdf` : produit par le convertisseur Kitware openradioss-to-vtkhdf
(outils/VTKHDF) à partir de son propre fichier de test `ImpactA048`, passé deux
fois (A048 et une copie A049) pour avoir deux pas de temps. Quatre pièces :
deux impacteurs, une plaque (avec 50 éléments érodés), une plaque SPH.
`ImpactA048` a été retiré du dépôt le 2026-12-25 (rien d'autre ne l'utilisait) ;
il reste dans l'historique git et chez Kitware.
Sert à test_hub_vue3d.py. Ne pas modifier.
