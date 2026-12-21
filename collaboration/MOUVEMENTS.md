# M4 — Conditions et chargements

| Fonction du préprocesseur | Starter | Périmètre du lot |
| --- | --- | --- |
| Blocage, vitesse initiale | /BCS, /INIVEL/TRA | Repères globaux ou fixes de la PR 57 |
| Force nodale ou distribuée | /CLOAD | Force par nœud ou résultante répartie à parts égales ou par aire |
| Pression | /PLOAD | Normale aux faces orientées |
| Accélération volumique | /GRAV | Charge de volume |
| Déplacement, vitesse, accélération imposés | /IMPDISP, /IMPVEL, /IMPACC | Translation sur X, Y ou Z, global ou local fixe, période facultative |

## Essai dans le bureau

1. Sur une étude maillée avec une sélection nommée libre suivant X, régler la fin du calcul à 0,001 s.
2. Ajouter un chargement, choisir « Accélération imposée (mm/s²) », la sélection et X. Coller les deux lignes suivantes.

```text
0 0
0.001 -50
```

3. Saisir 0,0002 s au début et 0,0006 s à l’arrêt. La vue doit montrer le sens −X et un pic de −30 à 0,0006 s. L’aperçu interpole sur la partie tabulée active sans extrapolation.
4. Sauvegarder, rouvrir et générer. Vérifier dans le Starter la direction X, le groupe, la fonction d’origine et les deux bornes dans les colonnes 41–60 et 61–80 de la ligne des facteurs. L’Engine conserve sa durée.
5. Essayer un blocage suivant X sur ces nœuds. La génération doit refuser le conflit et préserver les deux fichiers.

## Choix et limites

- Les temps sont absolus. Les champs vides gardent 0 et 1e31 pour reproduire les exports existants. Un arrêt après la fin du calcul est admis. Une période active ne décale pas la fonction.
- Un .shm avec IMPACC ou une borne explicite demande le format 5 pour empêcher un ancien lecteur d’ignorer la période. Les modèles antérieurs restent lisibles. Un repère fixe seul demande toujours le format 4.
- Les contrôles de directions restent conservateurs sur les nœuds communs, même pour des périodes distinctes. Les repères mobiles, les capteurs et les enchaînements sur un même axe restent à étudier. L’édition manuelle reste dans RadEdit Legacy.
- Documentation Starter sur [IMPACC](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/impacc_starter_r.htm), [IMPDISP](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/impdisp_starter_r.htm) et [IMPVEL](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/impvel_starter_r.htm).

## Rotations sur corps rigides

1. Créer un point de référence et le relier à une sélection par une seule liaison active de type /RBODY. Les points libres, les liaisons RBE2 et RBE3 et les nœuds de solides seuls sont exclus.
2. Dans Modèle, ajouter « Vitesse angulaire initiale », choisir la référence et saisir les composantes en rad/s. Le Starter écrit /INIVEL/ROT. Une translation initiale distincte peut utiliser la même référence.
3. Dans Calcul, ajouter un chargement sur cette référence. Choisir moment (N·mm), rotation (rad), vitesse angulaire (rad/s) ou accélération angulaire (rad/s²). Le Starter utilise respectivement /CLOAD, /IMPDISP, /IMPVEL et /IMPACC avec XX, YY ou ZZ. Les temps d’activation concernent les trois mouvements imposés.
4. Essayer un repère local et une courbe négative. Vérifier la flèche courbe violette, orientée selon la règle de la main droite. L’axe passe par le point de référence. Le repère fixe donne son orientation.
5. Contrôler qu’un blocage Tx laisse Rx libre et qu’un blocage Rx empêche la rotation imposée sur X ainsi qu’une vitesse initiale non nulle sur cet axe. Un moment peut être appliqué sur un axe bloqué.

Ces nouvelles grandeurs activent le format .shm 6. Les études sans ces options conservent leur format antérieur selon les fonctions utilisées. La vitesse angulaire initiale vise le degré de liberté du point de référence. Un champ de vitesses de rotation sur des nœuds de solides libres demanderait un autre traitement.

Références Starter [INIVEL](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/inivel_starter_r.htm) et [CLOAD](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/cload_starter_r.htm).
