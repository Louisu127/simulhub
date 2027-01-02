# Chantier explosifs et charge creuse

Document de domaine du chantier « modéliser les explosifs solides et leurs
interactions », avec la feuille de route par lots et les notes de décision.
Les conventions générales sont dans [CONVENTIONS.md](CONVENTIONS.md), le suivi
quotidien dans [JOURNAL.md](JOURNAL.md), la couverture matériaux dans
[MATERIAUX.md](MATERIAUX.md), les contacts dans [CONTACTS.md](CONTACTS.md).

État : **lot 0 (maquettes de faisabilité) terminé le 01/01/2027, en attente des
essais de Louis.** Aucune fusion vers `main` sans sa validation.

## Objectif final

Démonstration **3D quart de modèle** d'une charge creuse : détonation d'une
charge TNT, effondrement d'un liner cuivre en jet, pénétration d'une simple
plaque d'acier. Le quart (plans de symétrie `x=0`, `y=0`) est retenu plutôt
qu'un axisymétrique 2D : le passage en 2D Radioss (`/ANALY N2D3D=1`, `/QUAD`)
est un chantier séparé et lourd (voir [ROADMAP.md](ROADMAP.md), section
axisymétrique).

## Feuille de route par lots

| Lot | Contenu | État au 01/01/2027 |
| --- | --- | --- |
| 0 | Maquettes manuscrites de faisabilité : cylindre LAW51, plaque TYPE18, mini charge creuse ; chaîne Starter/Engine locale ; note de décision | **Terminé (IA), à essayer par Louis** — [maquettes/](explosifs/maquettes/) |
| 1 | `/DFS` dans SimulHub : `/DFS/DETPOINT` (point, nœud, groupe) et `/DFS/DETPLAN` ; pas de cordeau (`/DETCORD`) ni de ligne pour l'instant | **Terminé** : cœur `radcoeur` ([PR #115](https://github.com/Louisu127/simulhub/pull/115) fusionnée, 17 tests + Starter/Engine réels) et interface bureau lot 1b (`BoiteDetonation` + menus, 5 tests Qt, catalogue EN) |
| 2 | Matériaux/EOS dans `rad_materiaux_lois.toml` : LAW4 (+ EOS polynomial), LAW5 JWL, LAW6 (+ EOS ideal-gas), LAW51 Iform 12 ; LAW97 fusionnée via la [PR 113](https://github.com/Louisu127/simulhub/pull/113) | **Terminé le 02/01** : 2a ([PR #117](https://github.com/Louisu127/simulhub/pull/117) fusionnée) LAW4/LAW5/LAW6 + EOS compagnons ; 2b LAW51 Iform 12 + séries de phases ([PR #118](https://github.com/Louisu127/simulhub/pull/118)), Starter/Engine réels et avertissement 100214 éliminé |
| 3 | Domaine ALE/Euler + cylindre d'expansion dans SimulHub : `/PROP/SOLID Iale=2`, `/ALE/MUSCL`, initialisation des phases par régions et/ou `/INIVOL`, bords `/EBCS/NRF` | À faire ; maquette manuscrite validée |
| 4 | Couplage `/INTER/TYPE18` + plaque soufflée dans SimulHub | À faire ; maquette manuscrite validée |
| 5 | Charge creuse quart + cible acier : géométrie conique, liner, cible, maillage et coût maîtrisés | À faire ; mini maquette 4 phases validée |
| 6 | Finition, documentation utilisateur, démo reproductible après installation | À faire |

LAW97 (JWLB) reste la loi explosive pour les modèles **lagrangiens /
mono-matériau**. Le chemin de la charge creuse et des interactions fluide
structure est **LAW51 Iform 12** avec LAW5 (JWL) comme sous-matériau
explosif : LAW97 ne peut pas être sous-matériau de LAW51 (la liste autorisée
est LAW2, LAW3, LAW4, LAW5, LAW6, LAW10, LAW102, LAW133 ; seul LAW5 est un
explosif).

## Résultats du lot 0 (01/01/2027, OpenCourant 2026, Windows)

Les decks et scripts sont dans [explosifs/maquettes/](explosifs/maquettes/),
avec les CSV de mesures. Chiffres issus des listings Engine et des animations
converties en VTK.

### Chaîne solveur locale

- `RAD_CFG_PATH` doit pointer vers `<OpenRADIOSS>\hm_cfg_files` (et **non**
  `...\hm_cfg_files\config\CFG`, qui fait échouer le Starter avec
  `Reader configuration files are not available`).
- Compléter le `Path` avec `exec`,
  `extlib\intelOneAPI_runtime\win64`, `extlib\hm_reader\win64`,
  `extlib\h3d\lib\win64`.
- Starter : `starter_win64.exe -i <cas>_0000.rad -np 1` ; Engine :
  `engine_win64.exe -i <cas>_0001.rad -nt 4`.
- `exec\th_to_csv_win64.exe <fichier T01>` exporte les courbes globales ;
  `exec\anim_to_vtk_win64.exe <fichier A0xx>` écrit du VTK ASCII sur stdout.

### LAW97 lagrangien (rappel)

Deck 2 briques LAW97 + acier élastique, `/PROP/SOLID` + `/DFS/DETPOINT` :
Starter 0 erreur / 0 avertissement, Engine **8234 cycles, terminaison
normale**, masse constante, énergie interne des produits convertie en
cinétique. Le cube LAW97 + `/PROP/SOLID` + `/DFS/DETPOINT` passe aussi le
Starter. Voir [MATERIAUX.md](MATERIAUX.md) 1.3 et la
[PR 113](https://github.com/Louisu127/simulhub/pull/113), fusionnée le 01/01.

### Cylindre d'expansion quart (LAW51 3 phases + DETPLAN)

Maillage cartésien 2,4 × 2,4 × 4 cm, **2880 briques** (340 cuivre, 600 TNT,
1940 air), pas ~0,2 cm. Cartes : LAW51/10 cuivre, /11 TNT, /12 air, chacune
listant les sous-matériaux 1 (LAW4 cuivre), 2 (LAW5 TNT), 3 (LAW6 air) dans
le même ordre avec les `ALPHA_MAT` qui valent 1 pour la phase locale ;
`/PROP/SOLID` `Isolid=0 Ismstr=0 Iale=2` ; `/DFS/DETPLAN` en `z=0`, normale
`+z`, matériau 11 ; symétries `Tx=0` sur `x=0`, `Ty=0` sur `y=0`.

- Starter 0 erreur (4 avertissements cosmétiques), Engine **83 cycles /
  4,1 s** pour 12 µs avec 48 frames ; masse 32,21 g constante.
- Initialisation des fractions exacte : VF1=1 dans les parties cuivre,
  VF2=1 TNT, VF3=1 air.
- Détonation : front brûlé à ~0,67 cm/µs (attendu 0,693) ; pression de pic
  ~0,20 Mbar (PCJ annoncé 0,21).
- Expansion cuivre mesurée dans la tranche médiane : rayon moyen
  1,40 → 2,02 cm entre 0 et 12 µs ; le cuivre atteint les bords du domaine
  vers 11 µs (domaine air trop étroit).
- Dérive du bilan d'énergie ~−8 % à 12 µs sur ce maillage très grossier
  (1 à 3 mailles dans l'épaisseur du cuivre), sans `/ALE/MUSCL`.

### Plaque soufflée (TYPE18)

Domaine Euler 5 × 5 × 4 cm, **6400 briques** (144 TNT, 6256 air) ; plaque
acier lagrangienne 4 × 4 × 0,2 cm en **256 briques**, bords encastrés ;
surface fermée de **576 segments** (`/SURF/SEG`), `/GRBRIC/PART/10`
(parties Euler), `/INTER/TYPE18/1` avec `Istf=2`, `Stfval=1`, `Vref=0,3`,
`Gap=0,1`.

- Starter 0 erreur (6 avertissements, dont renumérotation normale des 576
  segments), Engine **1347 cycles / 88 s** pour 20 µs.
- La plaque se déforme en dôme : flèche centrale **0 → 0,28 cm** à 19,5 µs,
  cote max de 1,70 à 1,89 cm ; les bords encastrés restent à 1,60 cm.
- Le pas de temps initial est petit (~0,009 µs, nœud de couplage), puis
  remonte à ~0,03 µs. Dérive énergie ~−21 % : couplage penalty + maillage
  grossier, à améliorer (raffinement, gap/raideur, MUSCL).

### Mini charge creuse quart (LAW51 4 phases)

Domaine 2,25 × 2,25 × 4,5 cm, pas 0,125 cm, **11664 briques** (46 liner
cuivre, 676 TNT, 10418 air, 524 acier) ; cône classé par centre de brique
(ouverture 0,85, pointe à z=1,3, épaisseur liner 0,12), cible acier
z=3,3–3,8. Quatre LAW51 (10 cuivre, 11 TNT, 12 air, 13 acier) listant les
quatre sous-matériaux 1/2/3/4 ; deux LAW4 avec EOS polynomial distincts
(cuivre C1=1,38/C2=1,372 ; acier C1=1,75).

- Starter 0 erreur (5 avertissements), Engine **103 cycles / 10,6 s** pour
  8 µs ; masse 10,96 g constante.
- Le liner s'effondre et avance (cote max des cellules cuivre
  2,19 → 2,56 cm) mais le jet n'atteint pas la cible en 8 µs : le liner
  n'a qu'une maille d'épaisseur, la physique du jet n'est pas résolue.
- Dérive énergie ~−12 %.

## Décisions techniques proposées pour les lots suivants

1. **Formulation** : LAW51 Iform 12, sous-matériaux LAW4/LAW5/LAW6,
   `/PROP/SOLID Iale=2`. C'est le chemin RD-E:4602 et le seul qui accepte
   LAW5 comme explosif dans un multi-matériaux.
2. **Initialisation des phases** :
   - par **régions** (une `/PART` + un LAW51 mono-phase par région), validé
     et simple ; interfaces en escalier sur grille cartésienne ;
   - par **`/INIVOL`** (surface + `ALE_PHASE`) pour les formes lisses
     (cône, sphère) en production : format relevé dans
     `radioss2025/TABLE/inivol.cfg`, mais non encore essayé en calcul.
     C'est une action du lot 3.
3. **Cible de la charge creuse** : voie **tout eulérien à 4 phases**
   (air/TNT/cuivre/acier) retenue en première démo, pour rester dans le
   schéma RD-E:4602 et éviter la fuite et l'érosion TYPE18 sur un jet.
   La voie **cible lagrangienne + TYPE18** est validée par la maquette plaque
   et reste la solution du lot 4 (plaque soufflée) et une alternative pour la
   pénétration.
4. **Détonation** : `/DFS/DETPLAN` (fond de cylindre) et `/DFS/DETPOINT`
   (charge compacte) acceptent l'**identifiant du LAW51 explosif** (11 dans
   les maquettes), pas celui du LAW5 interne.
5. **Coût et maillage** : coût mesuré ~`9–17 µs elapsed par élément-cycle`
   sur 4 threads (sorties d'animation comprises). Une charge creuse
   réaliste à h ≈ 0,04 cm (liner 1–2 mm sur 4–5 mailles) représente
   ~1–2 millions de briques et un ordre de grandeur de **quelques heures**
   Engine sur ce PC ; les itérations de mise au point se font sur des
   maquettes 5–20 k éléments (~1–2 min). Le maillage final et le nombre de
   cycles seront recalés au lot 5.
6. **Bords** : les maquettes n'ont pas de frontière non réfléchissante ;
   prévoir `/EBCS/NRF` (ou agrandir le domaine) pour les runs d'expansion
   longs.

## Formats de cartes qui ont passé le Starter (2025/2026)

Les scripts des maquettes font foi avec les colonnes exactes. Points clés :

- `/MAT/LAW51/<id>` : titre, **carte blanche**, `Iform` (10 colonnes),
  carte `NU Nu_Vol` (2 × 20), puis lignes `MatID ALPHA_MAT`
  (`%10d%20lg`), 2 à 4 lignes.
- `/MAT/LAW4/<id>` : `RHO_I` ; `E nu` ; `A B n epsmax sigmax` ; `Pmin` ;
  `C epsdot0 m Tmelt Tmax` ; `RHOCP Tr`. EOS polynomial **séparé de même
  ID** : `/EOS/POLYNOMIAL/<id>` avec `C0 C1 C2 C3` puis `C4 C5 E0 Psh`.
- `/MAT/LAW5/<id>` : `RHO_I` ; `A B R1 R2 Omega` ;
  `D PCJ E0 Eadd IBFRAC QOPT` ; `P0 PSH Bunreacted`. Pas de carte
  `Tstart/Tstop` quand `Eadd=0`.
- `/MAT/LAW6/<id>` : `RHO_I` ; `Nu Pmin` (laisser les deux à 0/−1e30).
  `/EOS/IDEAL-GAS/<id>` : `Gamma P0 PSH T0` (4 valeurs en format 2025).
- `/PROP/SOLID/<id>` : carte 9 entiers/réel
  `Isolid Ismstr Iale Icpre Itetra10 Inpts Itetra4 Iframe Dn`, puis
  `qa qb h Lambda Mu`, puis `dt_min vdef_min vdef_max ASP_max COL_min`.
- `/DFS/DETPLAN/<id>` : `XP YP ZP TDET mat_IDDET` puis `NX NY NZ` (pas de
  titre). `/DFS/DETPOINT/<id>` : `XDET YDET ZDET TDET mat_IDDET`.
- `/GRBRIC/PART/<id>` : titre puis liste des IDs de parties.
- `/SURF/SEG/<id>` : titre puis `seg_ID n1 n2 n3 n4`.
- `/INTER/TYPE18/<id>` : carte `(grnod vide) surf grbric (vide) Igap (vide)
  Idel (vide) Istf` en colonnes fixes, puis `Stfval Vref Gap Tstart Tstop`.

## Lot 1 — composition des détonations `/DFS` dans `radcoeur`

Fonction livrée dans `radcoeur/rad_edition.py` (0.13, ED24) :

```python
ajout = ed.composer_detonation(
    modele, attente, ed.DETPOINT,          # ou ed.DETPLAN
    materiau=11, temps="0",
    # DETPOINT, une seule cible parmi :
    x=0, y=0, z=0.5,                       #   point libre
    # noeud=7,                             #   /DFS/DETPOINT/NODE
    # groupe=1001,                         #   /DFS/DETPOINT/SET sur /GRNOD existant
    # noeuds=[3, 8, 12],                   #   sélection : /NODE si 1 nœud, sinon /GRNOD/NODE + /SET
    # DETPLAN : x,y,z + nx,ny,nz
    titre="Charge principale")
attente = modele.ajouter(attente, ajout)
```

- Retourne un `AjoutCondition` (genre `DETPOINT`/`DETPLAN`) : `.texte` est le
  bloc de cartes (sans titre de carte, comme l'exige le format DFS), `.ids`
  porte la famille `DFS` et, le cas échéant, le `GRNOD` créé ; `.cible` est un
  libellé français pour la liste d'attente.
- Les identifiants DFS sont pris avec `_suivant(texte, "DFS")` : toutes les
  variantes (`DETPOINT`, `DETPOINT/NODE`, `DETPOINT/SET`, `DETPLAN`…) partagent
  le même pool. Le `/GRNOD/NODE` d'une sélection suit la règle ED17 (tri,
  dédoublonnage, 10 nœuds par ligne).
- Les cartes DFS sont classées dans la rubrique arbre `conditions_limites`
  (ajout de `"DFS"` à `RUBRIQUES`).
- Refus nommés (`ErreurEdition`) : plusieurs cibles à la fois, aucune cible,
  coordonnées incomplètes, normale de plan nulle, matériau/nœud non entier,
  `/GRNOD` existant absent, genre inconnu.

Vérifications du 01/01/2027 :

- 17 tests unitaires dans `tests/test_hub_rad_edition.py` (colonnes exactes,
  IDs en attente, création/réutilisation de GRNOD, refus, enregistrement +
  relecture/classement) ; suite `test_hub_rad_edition.py` complète verte.
- Quatre decks générés **par le code** via `ModeleEditable.enregistrer` puis
  passés au Starter OpenCourant 2026 : point libre, `NODE`, sélection `SET`
  (GRNOD 2 nœuds) et `DETPLAN` → **0 erreur / 0 avertissement**, avec le bon
  type de détonation relu ; l'Engine du cas `SET` termine normalement
  (8234 cycles).

Lot 1b (interface bureau, 02/01/2027, [PR #116](https://github.com/Louisu127/simulhub/pull/116)) : `bureau/hub_gui_detonation.py`
(`BoiteDetonation`, calquée sur `BoiteCondition`) branchée dans
`hub_gui_modele.py` — bouton « + Détonation » (ponctuelle / plane), bouton de
la sélection à la souris (« Détoner ces nœuds »), menus contextuels des groupes
(`/DFS/DETPOINT/SET`) et de la rubrique Conditions aux limites, méthode
`PanneauEdition.ouvrir_detonation`, et libellé dédié dans la liste d'attente
(famille d'IDs `DFS`). La boîte propose les 4 cibles ponctuelles (coordonnées,
ID nœud, groupe existant, nœuds sélectionnés), le matériau (pré-sélection du
premier explosif LAW5/LAW97/LAW51 du modèle), le temps et un aperçu en direct ;
5 tests Qt dans `tests/test_hub_modele.py`, catalogue anglais complété
(`test_hub_langue.py` vert, `maj_catalogues --verifier` OK).

## Lot 2a — LAW4/LAW5/LAW6 et EOS compagnons dans le schéma matériaux (02/01/2027, [PR #117](https://github.com/Louisu127/simulhub/pull/117))

Schéma `radcoeur/rad_materiaux_lois.toml` **v0.10** (aucune UI dédiée : la
fiche matériau est générée depuis le schéma, comme pour LAW97) :

- Nouveau type `fluide` (LAW6 air/gaz) ; LAW4 reste `elasto_plastique` et
  LAW5 JWL rejoint `explosif` à côté de LAW97.
- `law4_hyd_jcook` (`/MAT/LAW4`, alias CFG `LAW4/HYD_JCOOK`) : lignes
  `RHO` ; `E nu` ; `A B n epsmax sigmax` (champs JC réutilisés) ; `Pmin` ;
  `C epsdot0 m Tmelt Tmax` ; `RHOCP Tr`. Un contrôle `exige_par` réclame
  `capacite_thermique_volumique` si `temperature_fusion` est saisie
  (**erreur Starter 594** « Rho0Cp is zero … temperature dependency »).
- `law5_jwl` (`/MAT/LAW5`) : `RHO` ; `A B R1 R2 Omega`
  (`MAT_PDIR1/2`) ; `D PCJ E0 Eadd IBFrac QOPT` avec **IBFrac=QOPT=0 en
  constantes** (`=0`) ; `P0 PSH Bunreacted` ; ligne `Tstart/Tstop` toujours
  écrite (blanche sinon), car le lecteur CFG l'attend pour QOPT=0.
- `law6_hyd_visc` (`/MAT/LAW6`) : `RHO` ; `DAMP1` (viscosité cinématique
  `Nu`, nouvelle unité `cm2/s`, dimension L²/T) + `Pmin`.
- **EOS compagnons** : modèles de genre `eos` (`eos_polynomial`,
  `eos_ideal_gas`, tous deux alias CFG `EOS`, famille `MAT`) reliés à leur loi
  par la nouvelle clé `eos = "..."`. `composer_insertion` émet
  automatiquement la carte `/EOS/.../<même ID>` **juste après le `/MAT`** ;
  la validation du schéma refuse une référence `eos` absente ou non-`eos`.
  En-têtes : `/EOS/POLYNOMIAL/{id}` (option EOS 3 : `C0..C3` puis
  `C4 C5 E0 Psh`, `C6` 2026 laissé blanc) et `/EOS/IDEAL-GAS/{id}`
  (option EOS 12 : `Gamma P0 Psh T_initial` ; le .cfg 2026 exporte
  `IDEAL-GAS-VE` mais l'import accepte encore `IDEAL-GAS`, utilisé par les
  maquettes).
- Paramètres ajoutés : `hyd_pression_min`, `temperature_max`,
  `law6_viscosite_cine`, 14 paramètres JWL `law5_*`, 8 `eos_poly_*`,
  4 `eos_gaz_*` ; unités `cm/us`, `cm2/s`, `mm2/s`, `m2/s`. Groupes
  d'onglets : LAW5, LAW6, Hydro (Pmin commun LAW4/6), EOS polynomiale,
  EOS gaz.

Vérifications du 02/01/2027 :

- **Lecteur CFG indépendant** (`tests/test_hub_materiaux_cfg.py`,
  `SIMULHUB_CFG_RADIOSS` donné) : les 3 lois × 2 années de catalogue
  (2025/2026) × 3 systèmes d'unités × matériau complet/minimal passent,
  et les 2 EOS sont relues champ par champ avec `EOS_Options` fixé (3/12).
  11 nouveaux cas de test (structure/types, référence `eos` invalide,
  round-trip EOS, ordre MAT→EOS + drapeaux LAW5, **valeurs exactes des
  maquettes** en `g-cm-us` : 8,96 / 0,4229 / 0,0009…, 1,63 / 3,712 / 0,693 /
  0,21, 0,0012 / 1,4 / 1e-6). 87 tests dans ce fichier.
- **Starter + Engine réels** (OpenCourant 2026, dossier temporaire) :
  remplacement des trois blocs matériaux du cylindre lot 0 validé
  (`lot0_cyl_0000.rad`) par les cartes composées par SimulHub
  (mêmes IDs 1/2/3 et valeurs physiques, catalogue 2025) → Starter
  **0 erreur / 4 avertissements**, exactement les avertissements connus
  100214 (LAW51 ×3) et 100217 (PROP). Engine : **NORMAL TERMINATION**,
  83 cycles jusqu'à 12 µs, énergie interne en hausse (détonation),
  animations + T01 produits.
- Suite `tests/` complète verte à l'exception de l'échec préexistant
  `test_hub_bibliotheques.py::test_page_vide_et_import_sans_cfg`
  (3 actions au menu Bibliothèques — dont « Cartes préremplies » — contre
  2 attendues ; aucun fichier GUI touché en 2a). Suite legacy
  `outils/RadEdit/test_rad_materiaux.py` verte (193 tests, les 3 instantanés
  types/groupes/lois mis à jour) ; `maj_catalogues --verifier` OK.

### Lot 2b — LAW51 Iform 12 dans le schéma (02/01/2027, [PR #118](https://github.com/Louisu127/simulhub/pull/118))

- Nouveau type `multimateriau` et modèle `law51` (`/MAT/LAW51/{id}`, alias
  CFG `LAW51/MULTIMAT`) : carte TITRE, **carte BLANK explicite**, `Iform`
  figé à 12 (`%10d`), carte `NU/Nu_Vol` figée à `0 0`, puis la **série
  `law51_phases`** (colonnes `mat_id` entière et `alpha` réelle, 2 à 20
  termes) répétée en lignes `%10d%20lg` (`materialIds`,
  `MAT_ALPHA_Iflg12_phas`). Onglet dédié « LAW51 Iform 12 (phases) » ;
  l'UI tableau générique suffit (une sélection de sous-matériaux plus
  confortable viendra avec le lot 3).
- Cœur : `SpecLigne.blank` + `LigneProposee(None, "", texte="")` pour écrire
  les cartes `BLANK ;` des .cfg ; `SpecColonne.type = "entier"` (IDs).
  Le second lecteur CFG de test gère maintenant les `CARD_PREREAD` en `%d`,
  les `FREE_CARD_LIST` (phases répétées sans compteur) et saute les lignes
  deck complètement vides. **AttentionDeck** : une ligne vide dans la zone
  des phases LAW51 est lue par le Starter comme une phase `MatID=0`
  (erreur 99 « INCORRECT MATERIAL IDENTIFIER 0 ») : ne pas insérer de blank
  entre les LAW51 ni après la dernière phase lors de la génération groupée
  du lot 3.
- **Avertissement 100214 éliminé** : le .cfg (`mat_law51.cfg`, dernier bloc
  `FORMAT(radioss2023)`) décrit la carte NU avec 20 espaces littéraux puis
  `MAT_NU @20`, `MAT_Lamda @40` ; les maquettes lot 0 écrivaient `0 0` depuis
  la colonne 0, d'où le champ « non supporté ». Le composeur suit les
  positions du .cfg ; le Starter 2026 accepte les deux alignements mais le
  second ne produit plus le 100214.
- Vérifications : 5 tests dédiés dans `test_hub_materiaux_cfg.py` (structure,
  phases obligatoires, refus blank+champs, carte 3 phases + relecture CFG,
  variante 4 phases) ; **93 tests** dans ce fichier ; suite legacy
  `test_rad_materiaux.py` verte (193, instantanés types/filtrage + matériau
  complet enrichi des phases) ; suite `tests/` sans autre échec que le
  préexistant menu Bibliothèques.
- **Validation solveur** : les 6 cartes matériaux + 2 EOS + **3 LAW51** du
  cylindre sont maintenant toutes composées par SimulHub (copie temporaire
  `%TEMP%/opencode/lot2b_cyl/`) → Starter **0 erreur / 1 avertissement**
  (le 100217 PROP résiduel), Engine **NORMAL TERMINATION** 83 cycles / 12 µs.

### Décision maillage ALE/Euler Gmsh (prise le 02/01 avec la remarque de Louis)

Le maillage des domaines Euler/ALE sera fait **avec Gmsh dans le
pré-processeur SimulHub**, en extension du mailleur existant plutôt qu'en
nouvelle brique : `mailleur/ouvrier_gmsh.py` est déjà le seul module
important `gmsh` (Gmsh 5.0 installé), lancé en processus séparé par
`mailleur/hub_lanceur.py` (un plantage de Gmsh ne tue pas l'UI, le cœur ne
dépend pas de Gmsh). **Calendrier retenu : sous-lot 3a au démarrage du lot
3**, avant les cartes `/PROP/SOLID Iale=2` et l'initialisation des phases
(3b) :

1. grille cartésienne eulérienne d'une boîte (domaine + pas `h`), écrite en
   briques Radioss avec **groupes de parties par région** (air/TNT/cuivre
   du cylindre), en réutilisant les exporteurs de nœuds/briques existants ;
2. classification des régions par fonctions Gmsh (boîtes/cônes) ou centres
   d'éléments, à comparer au classement Python des maquettes ;
3. au lot 5, géométrie conique du liner et de la charge via CAO/STL + Gmsh
   (les maillages resteront des briques Euler structurées tant que possible,
   le balayage réglé dans l'étude mailleur).

Le cœur matériaux (lot 2) n'a pas d'attente maillage : les validations 2a/2b
utilisent les maillages des maquettes.

## Avertissements connus à éclaircir au lot 3

- **100214 LAW51** : ~~sur la carte `0 0` (`NU/Nu_Vol`)~~ **résolu au lot 2b**
  en alignant NU/NuVol sur les colonnes 20/40 du .cfg. S'il réapparaît sur
  d'autres cartes LAW51 (variantes Iform), traiter au lot 3.
- **100217 PROP/SOLID « card is missing »** : il réclame la carte optionnelle
  Sol2SPH. **Ne pas écrire `1 0 0`** : `Ndir=1` active la conversion SPH et
  provoque l'erreur 1911 (matériau SPH de partie 0). Le run est correct
  malgré l'avertissement ; tester une carte vide ou `0` au lot 3.
- **100217 PROP/SOLID « card is missing »** : il réclame la carte optionnelle
  Sol2SPH. **Ne pas écrire `1 0 0`** : `Ndir=1` active la conversion SPH et
  provoque l'erreur 1911 (matériau SPH de partie 0). Le run est correct
  malgré l'avertissement ; tester une carte vide ou `0` au lot 2.
- **3025 TYPE18 « segments renumérotés »** : normal.
- La dérive énergétique (8 à 21 % selon la maquette) et la diffusion des
  interfaces sont des défauts de maillage grossier, pas une validation
  physique. Ne pas conclure sur les valeurs d'expansion/flèche avant
  raffinement et `/ALE/MUSCL`.

## Références

- RD-E: 4602 *Euler Formulation* (cylindre d'expansion, LAW51/LAW5/LAW4/LAW6,
  `Iale=2`, `/DFS/DETPLAN`, facteur de pas 0,5) :
  <https://help.altair.com/hwsolvers/rad/topics/solvers/rad/euler_formulation_example_r.htm>
- Pages Altair : `/MAT/LAW51 (Iform 12)`, `/MAT/LAW4`, `/MAT/LAW5`,
  `/MAT/LAW6`, `/EOS/POLYNOMIAL`, `/EOS/IDEAL-GAS`, `/INTER/TYPE18`,
  `/INIVOL`, `/PROP/TYPE14`.
- Cartes lues dans
  `outils/OpenRADIOSS/hm_cfg_files/config/CFG/radioss2023..2026`
  (non copiées dans le dépôt, licence).
- Travail LAW97 : [PR 113](https://github.com/Louisu127/simulhub/pull/113), fusionnée dans `main` le 01/01/2027 (`87f27fd`).
