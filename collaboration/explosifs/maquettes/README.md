# Maquettes lot 0 — explosifs ALE, LAW51 et couplage TYPE18

Ces trois maquettes manuscrites valident la chaîne technique avant d'écrire le
moindre code de production SimulHub. Elles ne font pas partie du générateur de
decks : ce sont des cas de faisabilité autonomes (Python standard uniquement).

| Maquette | Script | Ce qui est validé |
| --- | --- | --- |
| Cylindre d'expansion (quart) | `gen_cylindre.py` | `/MAT/LAW51` Iform 12 à 3 phases, LAW4 cuivre + `/EOS/POLYNOMIAL`, LAW5 TNT, LAW6 air + `/EOS/IDEAL-GAS`, `/PROP/SOLID` `Iale=2`, `/DFS/DETPLAN`, symétries, expansion radiale |
| Plaque soufflée | `gen_plaque.py` | Domaine Euler TNT+air, plaque acier lagrangienne en briques, `/SURF/SEG` fermée, `/GRBRIC/PART`, `/INTER/TYPE18` (Istf=2), encastrement de bords |
| Mini charge creuse (quart) | `gen_charge_creuse.py` | LAW51 à **4 phases** (cuivre/TNT/air/acier), deux LAW4 avec EOS distincts, géométrie conique classée par centre de brique, `/DFS/DETPOINT` |

Les CSV de `resultats/` sont les mesures brutes extraites des animations VTK des
runs de référence du 01/01/2027 (installation OpenCourant 2026, Windows,
4 threads Engine).

## Reproduire un calcul

Les scripts écrivent leurs decks dans `decks/<cas>/` (ignoré par git).

```powershell
$py = "C:\Users\louis\Documents\SimulHub-chantier_reac\python\python.exe"
& $py gen_cylindre.py          # ou gen_plaque.py / gen_charge_creuse.py
```

Ensuite, dans le dossier du cas (`decks/cylindre`, ...), avec
`<OR>` le dossier d'installation OpenRADIOSS (celui qui contient `exec\`
et `hm_cfg_files\`) :

```powershell
$or = "<OR>"
$env:OPENRADIOSS_PATH = $or
# Important : RAD_CFG_PATH pointe sur hm_cfg_files, PAS sur ...\config\CFG
$env:RAD_CFG_PATH = Join-Path $or "hm_cfg_files"
$env:Path = (Join-Path $or "exec") + ";" +
            (Join-Path $or "extlib\intelOneAPI_runtime\win64") + ";" +
            (Join-Path $or "extlib\hm_reader\win64") + ";" +
            (Join-Path $or "extlib\h3d\lib\win64") + ";" + $env:Path

& (Join-Path $or "exec\starter_win64.exe") -i "lot0_cyl_0000.rad" -np 1
& (Join-Path $or "exec\engine_win64.exe")  -i "lot0_cyl_0001.rad" -nt 4
```

Noms de fichiers par cas : `lot0_cyl_*`, `lot0_plq_*`, `lot0_chg_*`.

## Relire les résultats

```powershell
# Courbes globales (énergies, masse, pas de temps) : T01 -> CSV
& (Join-Path $or "exec\th_to_csv_win64.exe") "lot0_cylT01"

# Animations Radioss A0xx -> VTK ASCII sur la sortie standard
& (Join-Path $or "exec\anim_to_vtk_win64.exe") "lot0_cylA024" > frame.vtk
```

Les scripts `analyser_*.py` appellent eux-mêmes `anim_to_vtk` sur toutes les
frames et recalculent des grandeurs (front de détonation, rayon du cuivre,
flèche de plaque, position du liner). Ils attendent `OPENRADIOSS_HOME=<OR>`
et lisent les frames dans `decks/<cas>/`.

```powershell
$env:OPENRADIOSS_HOME = $or
& $py analyser_cylindre.py
```

## Conventions communes

- Unités des decks : **cm, g, µs**, donc pression en **Mbar**
  (`1 Mbar = 10^11 Pa`). Les densités sont en g/cm³, les vitesses en cm/µs.
- Les matériaux dérivés d'une EOS portent le même identifiant que leur EOS
  (`/EOS/POLYNOMIAL/1` pour `/MAT/LAW4/1`, `/EOS/IDEAL-GAS/3` pour `/MAT/LAW6/3`).
- Chaque région est une `/PART` avec son propre `/MAT/LAW51` ; les cartes
  LAW51 listent les mêmes sous-matériaux dans le même ordre, avec les
  `ALPHA_MAT` à 1 pour la phase locale et 0 pour les autres. Aucun `/INIVOL`
  n'est nécessaire dans ce montage par régions.
- Ces decks sont volontairement grossiers (escalier cartésien, ~1 à 3 mailles
  dans les épaisseurs) : ils valident des cartes et des ordres de grandeur de
  coût, pas une valeur physique de démonstration.
