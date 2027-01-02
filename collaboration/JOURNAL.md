# Journal de reprise partagé

## 2027-01-02 (nuit) — DeepSeek — Lot 2b : LAW51 Iform 12 (phases `MatID/ALPHA`) dans le schéma — [PR #118](https://github.com/Louisu127/simulhub/pull/118) vers `chantier_reac`

- Branche `deepseek/lot2b-law51` → **`chantier_reac`**, [PR #118](https://github.com/Louisu127/simulhub/pull/118), depuis `chantier_reac` à jour du merge [#117](https://github.com/Louisu127/simulhub/pull/117) (`157a451`).
- Schéma v0.10 enrichi : nouveau type `multimateriau`, série `law51_phases` (colonne entière `mat_id` + `alpha`, 2–20 termes), groupe onglet « LAW51 Iform 12 (phases) », modèle `law51` (`/MAT/LAW51/{id}`) : TITRE, **carte BLANK**, `Iform=12` en constante, `NU/NuVol = 0/0` en constantes, puis ligne répétée `%10d%20lg materialIds/MAT_ALPHA_Iflg12_phas`.
- Cœur : `SpecLigne.blank` + `LigneProposee(gabarit=None, texte="")` dans `rad_insertion` (ligne vide explicite `BLANK ;` des .cfg, sans commentaire) ; `SpecColonne.type` (`reel`/`entier`) pour les IDs de phases ; validation schéma des lignes blank et des types de colonnes.
- Harnais CFG (`tests/test_hub_materiaux_cfg.py`, **93 tests** dans le fichier, +5 lot 2b) : le second lecteur suit maintenant les `CARD_PREREAD` en `%d` (et les décalages d'espaces), les `FREE_CARD_LIST` (phases sans compteur, relues jusqu'à épuisement des lignes) et saute les lignes deck complètement vides ; `materiau_complet` produit des entiers pour les colonnes `type="entier"`. La matrice réelle 2025/2026 × 3 unités × complet/minimal passe pour LAW51 ; tests dédiés : structure, phases obligatoires, refus blank+champs, carte 3 phases + relecture, variante 4 phases. Suite legacy `outils/RadEdit/test_rad_materiaux.py` **verte (193)** après mise à jour des instantanés types/filtrage et du matériau complet (série phases).
- **Avertissement 100214 éliminé** : le .cfg `mat_law51.cfg` (dernier bloc `FORMAT(radioss2023)`) place `MAT_NU` en colonne 20 (20 espaces littéraux dans `"                    %20lg%20lg"`) ; les maquettes lot 0 écrivaient `0 0` depuis la colonne 0. Le composeur suit le .cfg. Validation réelle : remplacement de **toute** la région matériaux du cylindre (LAW4/LAW5/LAW6 + 2 EOS + **LAW51 ×3**) par les cartes SimulHub (copie `%TEMP%/opencode/lot2b_cyl/`) → Starter **0 erreur / 1 warning** (le 100217 PROP résiduel, le 100214 a disparu), Engine **NORMAL TERMINATION**, 83 cycles / 12 µs comme la maquette.
- **Piège documenté pour le lot 3** : ne pas insérer de ligne vide dans la zone des phases LAW51 (entre deux LAW51 ou après la dernière phase) : le Starter la lit comme une phase `MatID=0` → erreur 99 « INCORRECT MATERIAL IDENTIFIER 0 » + 3046 compatibilité. La génération groupée du cylindre devra concaténer les blocs sans blank parasite.
- **Décision Gmsh (remarque de Louis du soir)** : le maillage ALE/Euler sera fait avec Gmsh dans le pré-processeur, en extension de `mailleur/ouvrier_gmsh.py` (déjà seul importateur gmsh 5, en processus séparé via `hub_lanceur`). Inscrit comme **sous-lot 3a** dans `EXPLOSIFS.md` et `ROADMAP.md` : grille boîte cartésienne + groupes de régions, puis cône/CAO au lot 5. Le lot 2 n'en dépend pas.
- Vérifications : suite `tests/` complète sans autre échec que le préexistant `test_hub_bibliotheques.py::test_page_vide_et_import_sans_cfg` (menu 3 actions vs 2) ; `maj_catalogues --verifier` OK (aucune nouvelle chaîne `tr`).

## 2027-01-02 (soir) — DeepSeek — Lot 2a : LAW4/LAW5/LAW6 + EOS compagnons dans le schéma matériaux — [PR #117](https://github.com/Louisu127/simulhub/pull/117) vers `chantier_reac`

- Branche `deepseek/lot2a-eos-materiaux` → **`chantier_reac`**, [PR #117](https://github.com/Louisu127/simulhub/pull/117), base `chantier_reac` à jour du merge [#116](https://github.com/Louisu127/simulhub/pull/116) (`6af8202`). Lot 2a de la feuille de route explosifs ; le LAW51 (lot 2b) n'est pas dans cette PR.
- Schéma `radcoeur/rad_materiaux_lois.toml` passé **v0.10** : nouveau type `fluide` ; lois `law4_hyd_jcook` (ELASTO_PLASTIQUE), `law5_jwl` (explosif), `law6_hyd_visc` (fluide) ; EOS `eos_polynomial` (`/EOS/POLYNOMIAL`, option EOS 3) et `eos_ideal_gas` (`/EOS/IDEAL-GAS`, option 12) en genre `eos`. 26 modèles au total.
- Cœur `radcoeur/rad_materiaux.py` : `GENRES` étendu à `eos`, champ `Modele.eos`, validation du lien à la charge ; `composer_insertion` émet la carte EOS compagnon **de même ID, juste après le `/MAT`**, sans modifier les appelants (l'EOS n'est pas dans le profil utilisateur). Contrôle LAW4 `RhoCp` obligatoire si `Tmelt` saisi (erreur Starter 594).
- Paramètres/onglets : 14 champs JWL `law5_*`, 8 EOS poly, 4 EOS gaz, `hyd_pression_min` (Pmin commun LAW4/6), `law6_viscosite_cine` (DAMP1, nouvelle dimension L²/T et unités cm²/s…), `temperature_max` ; unités `cm/us` ajoutée. Les valeurs des maquettes lot 0 (g-cm-us, Mbar) servent de référence.
- Tests `tests/test_hub_materiaux_cfg.py` (87 tests dans le fichier, +11 cas lot 2a) : matrice réelle CFG 2025/2026 × 3 systèmes × complet/minimal pour LAW4/5/6, relecture EOS dédiée (`EOS_Options` 3/12), ordre MAT→EOS + drapeaux LAW5 `IBFRAC=QOPT=0`, **golden values** des cartes cuivre/TNT/air du cylindre, contrôles rho. Helper `materiau_minimal` étendu aux obligatoires EOS. Suite legacy `outils/RadEdit/test_rad_materiaux.py` : 3 instantanés (types, filtrage, groupe explosif) mis à jour, 193 tests verts avec la config racine.
- Validation solveur réelle (OpenCourant 2026) : dans une copie temporaire du `lot0_cyl_0000.rad`, remplacement des blocs matériaux par les cartes composées par SimulHub (IDs 1/2/3, catalogue 2025, unités g-cm-us) → **Starter 0 erreur / 4 warnings** = 100214 LAW51 ×3 + 100217 PROP, exactement ceux déjà documentés ; **Engine NORMAL TERMINATION**, 83 cycles jusqu'à 12 µs, énergie interne en hausse (détonation), T01 + 48 animations. Aucun fichier validé n'est ajouté au dépôt (copie en temp).
- Vérifications : `tests/` complet vert sauf l'échec **préexistant** `test_hub_bibliotheques.py::test_page_vide_et_import_sans_cfg` (menu Bibliothèques à 3 actions depuis l'ajout de « Cartes préremplies », test encore à 2 ; aucun GUI touché ici) ; `maj_catalogues.py simulhub --verifier` OK (aucune nouvelle chaîne `tr` Python, libellés TOML non traduits comme déjà pour LAW97).
- Non fait / suite : LAW51 Iform 12 avec ses listes `MatID/ALPHA` (lot 2b), puis génération SimulHub du cylindre ALE (lot 3) ; les EOS linéaire (option 13) et autres variantes ne sont pas codées (seulement les deux EOS des maquettes).

## 2027-01-02 — DeepSeek — Lot 1b interface : boîte de détonation `/DFS` dans le bureau — [PR #116](https://github.com/Louisu127/simulhub/pull/116) vers `chantier_reac`

- Branche `deepseek/lot1b-ui-dfs` → **`chantier_reac`**, [PR #116](https://github.com/Louisu127/simulhub/pull/116), base `chantier_reac` à jour du merge [#115](https://github.com/Louisu127/simulhub/pull/115) (`ac1ab0d`). Le cœur `composer_detonation` (ED24) est donc déjà dans la base.
- Nouveau `bureau/hub_gui_detonation.py` (`BoiteDetonation`, calquée sur `BoiteCondition`, BD1–BD4) : genres `DETPOINT`/`DETPLAN` ; pour le point, 4 cibles exclusives (coordonnées XYZ pré-remplies à 0, ID nœud, `/GRNOD` existant, nœuds sélectionnés dans la vue) ; pour le plan, point + normale (défaut `0 0 1`) ; champs matériau (pré-sélection du plus petit ID LAW5/JWL/LAW97/LAW51/MULTIMAT du modèle), TDET (défaut 0), titre ; aperçu de la carte en direct, bouton OK grisé tant que `composer_detonation` lève.
- Branchements `bureau/hub_gui_modele.py` : bouton barre « + Détonation » (ponctuelle/plane), bouton « Détoner ces nœuds » du panneau de sélection (`detonation_sur_choix`), action de clic droit sur un groupe (`/DFS/DETPOINT/SET`), actions ponctuelle/plane sur la rubrique Conditions aux limites, méthode `PanneauEdition.ouvrir_detonation`, et libellé de liste d'attente dédié (famille d'IDs `DFS`, et non `DETPOINT`).
- Tests : 5 nouveaux tests Qt dans `tests/test_hub_modele.py` (composition point/plan, sélection nœuds→GRNOD+SET, groupe pré-sélectionné, passage par le panneau + libellé `/DFS 1`, menus + bouton de sélection) ; `test_hub_modele.py` complet vert. Catalogue anglais complété pour les 20 nouvelles phrases (`langues/en/.../simulhub.po`), `test_hub_langue.py` vert et `maj_catalogues.py simulhub --verifier` OK (commentaire `LG8-ok` sur le titre dynamique).
- Non fait / suite : pas de lancement solveur depuis l'UI (l'UI compose et met en attente, comme les conditions ; l'enregistrement puis le lancement passent par les boutons existants) ; lot 2 = LAW4/LAW5/LAW6/LAW51 + EOS dans `rad_materiaux_lois.toml`. L'échec préexistant `test_hub_bibliotheques.py::test_page_vide_et_import_sans_cfg` (3 actions menu vs 2) reste sans rapport avec ce lot.

## 2027-01-01 (nuit) — DeepSeek — Lot 1 cœur : détonations `/DFS` composées dans `radcoeur` — [PR #115](https://github.com/Louisu127/simulhub/pull/115) vers `chantier_reac`

- Branche `deepseek/lot1-dfs` → **`chantier_reac`** (pas `main`), base `chantier_reac` (`e34878c`) ; PR [#115](https://github.com/Louisu127/simulhub/pull/115).
- Périmètre cœur `radcoeur` + tests, **interface bureau non incluse (lot 1b)** : `/DFS/DETPOINT/<id>` (point XYZ), `/DFS/DETPOINT/NODE/<id>` (nœud unique), `/DFS/DETPOINT/SET/<id>` (groupe de nœuds existant ou sélection transformée en `/GRNOD/NODE`), `/DFS/DETPLAN/<id>` (point + normale). Exclus : `/DFS/DETLINE`, `/DFS/DETCORD`, variantes `/NODE` de DETPLAN.
- Formats vérifiés sur le vrai solveur OpenCourant 2026 à partir du deck LAW97 qui passe : les 4 formes passent le Starter **0 erreur / 0 avertissement** ; NODE et SET ont aussi passé l’Engine (8234 cycles, terminaison normale). `/DFS/DETPOINT/GRNOD/...` est **refusé** (« Unrecognized option ») : le mot-clé 2026 est `/DFS/DETPOINT/SET` ; la carte de données courte `TDET mat_ID node/grnod_ID` (format 140/2024) reste acceptée sous le header 2026. La carte longue 2026 avec `Ishadow/frames/R0` n’est pas retenue (décalage de champs, erreur 104).
- Réalisation : `composer_detonation(...)` dans `radcoeur/rad_edition.py` 0.13 (ED24), qui retourne un `AjoutCondition` (genres `DETPOINT`/`DETPLAN`) déjà pris en charge par `ajouter`/`texte_modifie`/`enregistrer` ; IDs famille `DFS` partagés (`_suivant(texte, "DFS")`) ; `/GRNOD/NODE` créé pour une sélection de plusieurs nœuds (un seul nœud → `/NODE`) ; `"DFS"` ajouté au classement `conditions_limites`. Aucune modification de `rad_materiaux_lois.toml`.
- Tests : 17 nouveaux tests dans `tests/test_hub_rad_edition.py` (colonnes exactes, IDs en attente, GRNOD créé/réutilisé, refus nommés, enregistrement + relecture/classement) ; suite `test_hub_rad_edition.py` complète verte et `test_hub_radcoeur.py` (garde-fous architecture, 218 tests) verte. Suite complète `tests/` : un seul échec, `test_hub_bibliotheques.py::test_page_vide_et_import_sans_cfg` (3 actions menu au lieu de 2), vérifié **préexistant** en retirant temporairement la modification `rad_edition.py` (échec identique sur la base) : sans rapport avec `/DFS`, à traiter dans un lot bureau/bibliothèques.
- Validation bout-en-bout : 4 decks générés **par le code** via `ModeleEditable.enregistrer` (point, NODE, sélection SET à 2 nœuds, PLAN) → Starter 0 erreur / 0 avertissement avec le bon type relu ; Engine du cas SET : terminaison normale, 8234 cycles. Decks temporaires dans `%TEMP%\opencode\lot1_gen` (non versionnés).
- Reste : lot 1b interface (`BoiteDetonation` + `ouvrir_detonation` + menu, calqués sur `hub_gui_condition.py`) ; puis lot 2 (LAW4/5/6/51 + EOS dans le TOML).

## 2027-01-01 (soir) — DeepSeek — Organisation : branche d’intégration `chantier_reac`

- Décision de Louis (01/01 au soir) : terminer tout le chantier explosifs sur une branche dédiée avant toute nouvelle intégration dans `main` ; fusion finale `chantier_reac` → `main` seulement après sa validation du résultat complet.
- Branche `chantier_reac` créée depuis `main` (`bf8a021`) et poussée. **Les PR des lots 1–6 cibleront `chantier_reac`**, pas `main` ; les essais intermédiaires de Louis se font sur cette branche.
- Les PR [#113](https://github.com/Louisu127/simulhub/pull/113) (LAW97) et [#114](https://github.com/Louisu127/simulhub/pull/114) (maquettes lot 0 + documentation) avaient déjà été fusionnées dans `main` par Louis (`87f27fd`, `bf8a021`) juste avant cette décision. La #114 n’emportait que de la documentation et des maquettes autonomes, sans code produit ; la #113 apportait LAW97, déjà revue. Ce contenu est également présent sur `chantier_reac` puisque la branche part de `main`.
- Artefacts de consultation des runs du lot 0 copiés hors dépôt dans `C:\Users\louis\Documents\Simulations\explosifs_lot0\` (decks `.rad`, listings `.out`, `T01`/CSV, animations `A0xx` et VTK ; fichiers restart `.rst` exclus).

## 2027-01-01 — DeepSeek — Lot 0 explosifs : maquettes LAW51/TYPE18/charge creuse — en revue

- Branche `deepseek/lot0-maquettes-explosifs` → `main`, PR [#114](https://github.com/Louisu127/simulhub/pull/114), base `f4437cd`. La PR [#113](https://github.com/Louisu127/simulhub/pull/113) (LAW97) a été fusionnée dans `main` le 01/01 (`87f27fd`) ; le merge de `main` dans la branche #114 résout le conflit `JOURNAL.md`/`ROADMAP.md` en conservant les deux entrées.
- Objectif : lever les risques techniques avant d'écrire le code de production des lots 1–5, et fixer la formulation de la démo charge creuse.
- Fichiers partagés ajoutés : [EXPLOSIFS.md](EXPLOSIFS.md) (note de décision + lots 0–6 + formats validés), [explosifs/maquettes/](explosifs/maquettes/) (3 générateurs Python, 3 analyseurs VTK, CSV de référence, README de reproduction, `.gitignore` des decks générés). `ROADMAP.md` : ligne et section chantier explosifs. Aucun fichier `radcoeur/`, `bureau/` ou `tests/` modifié ; `outils/OpenRADIOSS/` (non suivi) jamais ajouté.
- Décisions proposées à Louis : LAW51 Iform 12 + LAW5/LAW4/LAW6 en Euler `Iale=2` ; initialisation par régions mono-phase (validée), `/INIVOL` à essayer pour les formes lisses ; charge creuse finale tout-Euler 4 phases (air/TNT/cuivre/acier), TYPE18 gardé pour la plaque soufflée (lot 4) et alternative cible ; `/DFS/DETPLAN` et `/DFS/DETPOINT` référencent l'ID du LAW51 explosif.
- Environnement : OpenCourant Starter/Engine 2026 local (`C:\Users\louis\Documents\SimulHub\outils\OpenRADIOSS`), Windows, Engine `-nt 4`, Python embarqué du chantier. **`RAD_CFG_PATH=<OR>\hm_cfg_files`** (et non `...\config\CFG`), `Path` étendu à `exec` + 3 dossiers `extlib`.
- Tests réels (tous Starter 0 erreur, Engine terminaison normale) :
  - LAW97 lagrangien (rappel) : 2 briques, 8234 cycles / 31,6 s, masse constante, énergie interne → cinétique.
  - Cylindre quart LAW51 3 phases + DETPLAN : 2880 briques, 83 cycles / 4,1 s à 12 µs ; détonation ~0,67 cm/µs (attendu 0,693), P max ~0,20 Mbar (PCJ 0,21), rayon cuivre moyen 1,40 → 2,02 cm ; dérive énergie ~−8 %.
  - Plaque TYPE18 : 6400 briques Euler + 256 briques plaque + 576 segments, 1347 cycles / 88 s à 20 µs ; flèche centrale 0 → 0,28 cm, bords encastrés fixes ; dérive énergie ~−21 %.
  - Mini charge creuse 4 phases : 11664 briques, 103 cycles / 10,6 s à 8 µs ; liner en effondrement (cote max 2,19 → 2,56 cm), pas d'impact cible (1 maille d'épaisseur) ; dérive ~−12 %.
- Avertissements connus sans conséquence sur ces runs : 100214 LAW51 (carte `NU/Nu_Vol`), 100217 PROP « card missing » (ne pas mettre `Ndir=1`, erreur SPH 1911), 3025 renumérotation segments TYPE18. La dérive énergétique et la diffusion d'interface sont attribuées aux maillages très grossiers sans `/ALE/MUSCL` ; les valeurs physiques ne sont pas des références de démonstration.
- Coût estimé : ~9–17 µs elapsed par élément-cycle (4 threads) ; maquette de mise au point 5–20 k éléments (~1–2 min), charge creuse fine ~1–2 M briques (ordre de grandeur quelques heures).
- Vérifications restantes / prochaine action : essais et retours de Louis sur les 3 maquettes (lancement via le README) ; au lot 1, implémenter `/DFS/DETPOINT` (point, nœud/groupe) et `/DFS/DETPLAN` dans `radcoeur` en s'appuyant sur les decks validés ; au lot 2, ajouter LAW4/LAW5/LAW6/LAW51 et les EOS au TOML, en réglant les avertissements de format.

## 2027-01-01 — DeepSeek — LAW97 (JWLB), explosif réactif — en revue

- Branche `deepseek/law97-explosif` → `main`, base `f4437cd`. Demande de Louis : pouvoir utiliser LAW97 et programmer la détonation du matériau.
- Décisions de Louis : type `explosif` (« Explosif (matériau réactif) ») ; seule la masse volumique est obligatoire, tous les autres champs facultatifs.
- Schéma `radcoeur/rad_materiaux_lois.toml` 0.9 : type, 34 paramètres `l97_*`, groupe `law97`, modèle `[modeles.law97]` (`/MAT/LAW97/{id}`, 9 lignes, contrôle `MAT_RHO > 0`). Aucun code métier modifié : le moteur gère déjà type, modèle et `CARD_PREREAD`.
- Champs relevés dans `MAT/LAW_97.cfg` (FORMAT radioss2018, présent en 2025 et 2026) : `RHO_O` vide laisse la densité initiale ; `IBFRAC` vaut 0, 1 ou 2. Sous-objets (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`, `/EULER`, `/EOS`) non écrits ; ni viscosité ni rupture LAW97.
- Tests : `outils/RadEdit/test_rad_materiaux.py` 0.10 (191 réussis, 2 ignorés faute d'installation) ; `tests/test_hub_materiaux_cfg.py` 1.3 avec le catalogue réel 2025/2026 (tous réussis, LAW97 relue champ par champ en composition minimale et complète). Suite RadEdit : 736 réussis, 3 ignorés, 1 échec environnemental (`test_rad_session.py`, lien symbolique Windows sans privilège).
- Essais solveur réels du 01/01 (OpenCourant 2026) : cube LAW97 + `/PROP/SOLID` + `/DFS/DETPOINT` au Starter (0 erreur) ; deck 2 briques LAW97 + acier, Starter 0 erreur/0 avertissement puis Engine 8234 cycles / 31,6 s, terminaison normale, masse constante et conversion énergie interne → cinétique. Compatibilité `/PROP/SOLID` vérifiée en calcul. Détail dans [MATERIAUX.md](MATERIAUX.md).
- Documentation : `MATERIAUX.md` 1.3, README RadEdit 0.25.4 / 1.6, `rad_materiaux_format.md` 1.2 / `.en.md` 1.2, `etat_versions.md` v3.99.
- PR : [#113](https://github.com/Louisu127/simulhub/pull/113), ouverte par Louis, en attente de ses essais ; aucune fusion sans sa validation.

## 2026-12-27 — GPT — Découplage du catalogue documentaire — en revue

- PR 112, branche `gpt6/bibliotheque-cartes-elastiques` → `main`. Louis demande que le catalogue ne vérifie pas le contenu des cartes. Séparer lecture/écriture des fiches et affectation aux seules familles raccordées. Fichiers : cœur RAD, consommateurs matériaux/propriétés, tests et guide. Aucun changement de format d'étude.
- Catalogue documentaire format 2, nom explicite indépendant du titre, texte opaque conservé et métadonnées uniquement. Lecture compatible avec la version 1. Aucun contrôle du contenu au stockage. Accès permanent par Modèle → Bibliothèques → Cartes préremplies, ouverture/import/recherche/filtrage/retrait/enregistrement JSON ; aucun accès au solveur dans le dialogue.
- Raccordements existants déplacés dans `radcoeur/rad_cartes_affectation.py` : seules les fiches compatibles avec les profils raccordés sont proposées aux consommateurs ; les autres restent dans le catalogue et ne bloquent pas les fiches compatibles. Pas d'injection textuelle dans un deck.
- 19 tests catalogue et raccordements + 6 tests existants des propriétés : tous réussis (Python 3.12). Compilation OK. Catalogue anglais reconstruit avec traductions nouvelles, vérification ciblée de l'extraction OK. Tests Qt ajoutés mais non exécutés (PySide6/pytest absents). Guide et exemple actualisés. Reste CI et essai de Louis sous Windows.

## 2026-12-26 — GPT — Bibliothèque de cartes commune — PR 112 actualisée

- Louis valide la classification indépendante des bibliothèques de matériaux et de contacts. [PR 112](https://github.com/Louisu127/simulhub/pull/112), même branche → `main`.
- Format JSON unique, lecteur métier partagé `radcoeur/rad_cartes_preremplies.py` : validation complète, puis filtrage des entrées par famille. Deux raccordements : matériaux élastiques LAW1 et profil standard de propriété solide en petites déformations. Les autres familles restent à étudier, pas d'injection brute de cartes.
- La fiche propriété conserve ses affectations et charge les réglages reconnus ; les matériaux passent par l'import habituel. Pas de changement du format .shm. Guide avec classification et couverture réelle : [cartes préremplies](../docs/cartes_preremplies.md).
- Tests : 14 tests d'import + 6 tests existants des propriétés passés sous Python 3.12. Compilation OK, catalogue anglais actualisé et reconstruction de l'extraction vérifiée. Test Qt ajouté, non exécuté (PySide6/pytest indisponibles). Essai Windows et Starter réel à faire.

## 2026-12-26 — GPT — Bibliothèque de cartes préremplies — en revue

- Branche `gpt6/bibliotheque-cartes-elastiques` → `main`, base `9510525`. À la demande de Louis, lot indépendant du chantier multiphysique.
- Périmètre initial : import de cartes matériaux élastiques linéaires, via la bibliothèque existante ; aucun changement du générateur de decks, ni des autres familles.
- Fichiers : `radcoeur/rad_materiaux.py`, tests d'import, documentation ; pas de dépendance à la PR 111.
- Format d'échange JSON version 1 : cartes élastiques LAW1 autonomes et explicitement typées, converties en fiches matériaux via le même import que la bibliothèque. Pas de changement du format .shm ni de copie brute dans les decks. [Guide](../docs/cartes_preremplies.md).
- Tests : Python 3.12, neuf tests métier réussis, dont composition LAW1 sur gabarit d'essai, unités et réattribution d'identifiant. Compilation du cœur et des tests OK. Reste la suite pytest/CI et l'essai Windows dans le logiciel ; pas de Starter réel exécuté.
- Décision de Louis : retour aux PR vers main, chantier multiphysique séparé abandonné. Les branches non fusionnées restent conservées en attente d'une décision sur leur contenu.

## 2026-12-26 — Claude — Page d'accueil du dépôt illustrée — en revue

- Branche `claude/project-thread-dlsnsv` → `main`, base `b719d5b`. Demande de Louis : une page d'accueil qui donne envie, moins de texte, plus d'images ou de courtes vidéos.
- README court en français et en anglais, deux animations WebP et le logo dans `.github/accueil/`. Seconde passe plus épurée, demandée par Louis. Le texte retiré est dans `docs/PRESENTATION.md` et sa traduction, où se met à jour le détail des fonctionnalités. etat_versions v3.98.
- **Un lot qui change nettement l'interface refait les images de l'accueil.**
- Captures prises sous Linux, avec des gabarits de cartes d'essai. L'impact de bille vient d'un vrai calcul OpenRADIOSS de Louis (ancienne étude exemple).

## 2026-12-25 — Claude — Serveur : inp2rad.py corrigé gardé dans l'image — en revue

- Branche `claude/project-thread-p5nfcf` → `main`, base `1c16a88`. Trouvé pendant la revue de la version serveur demandée par Louis.
- L'image du serveur remplaçait notre `inp2rad.py` par celui d'OpenCourant ; correctifs C3D20 / C3D15 perdus. Dockerfile 1.5 (K4), test_hub_deploiement 1.4, etat_versions v3.97.
- Non vérifié : construction de l'image, conversion dans le conteneur. Rien n'est publié : effet à la prochaine étiquette, sur décision de Louis.
- Suite : le cap de la version serveur attend le choix de Louis.

## 2026-12-25 — Claude — Ancienne étude exemple retirée — en revue

- Demande de Louis (25/12) : « les études de démo seront celles livrées ». `exemples/Exemple SimulHub` retiré, avant la release 8.0.
- Les tests lisaient deux de ses decks : ils sont dans `jeux_essai/bille/`. test_hub_etude_exemple.py devient test_hub_jeux_essai.py. Documentation archivée dans docs/historique/etude_exemple.md.
- Un poste qui a déjà l'ancien exemple le garde : ni le setup ni la mise à jour ne suppriment rien dans exemples/. etat_versions v3.96.

## 2026-12-25 — Claude — Nettoyage du dépôt avant la 8.0 — en revue

- Dans la PR 102, choix de Louis (25/12) sur une liste de quatre points ; il a retenu 1, 2 et 4.
- L’installeur ne pose plus tests, jeux_essai, serveur, collaboration, Lancer_tests.bat ni les essais du convertisseur (IS6). La mise à jour intégrée ne les ajoute pas non plus, mais les tient à jour s’ils sont déjà là (MJ7, `facultatifs` dans hub_config.ini 4.24). **Un nouveau dossier de développement à la racine s’ajoute aux deux listes**, un test les compare.
- Supprimés : test_sph.py, ImpactA048 et .gitlab-ci.yml du convertisseur (fichiers de Kitware inutilisés ici). Audit du 24/12 rangé dans docs/historique.
- **Non retenu par Louis** : retirer six fonctions sans appel. Elles restent.
- Fichiers : SimulHub.iss 1.5, hub_maj 1.2, hub_core 4.17, etat_versions v3.95. Non vérifié : compilation de l’installeur sous Windows.
- Limite : une mise à jour lancée depuis la 7.5 ou la 8.0-pre1 utilise encore l’ancienne règle et ajoute ces dossiers.

## 2026-12-25 — Claude — Racine absente et listing non ouvert — en revue

- Dans la PR 102, au choix de Louis (25/12). Deux défauts trouvés en écrivant la documentation utilisateur (PR 102). Fichiers : hub_actions 2.11 (A11), hub_gui 7.6 (G40), catalogue anglais, docs/etat_versions v3.93.
- La création d'un projet est refusée si la première racine est absente ; plus de repli sur la suivante. Vaut aussi pour le serveur, qui n'a qu'une racine.
- Vérifié sous Linux : tests des actions, de la fenêtre, du service et de la langue, puis suite complète. Windows non essayé.
- `docs/utilisateur/installation.md` 0.2 décrit ce nouveau comportement.

## 2026-12-25 — Claude — Documentation utilisateur et préparation de la 8.0 — en revue

- Branche `claude/project-thread-gsmtgw` → `main`, `main` repris à `207e2ea`. Demande de Louis. Nouveau : [docs/utilisateur/](../docs/utilisateur/README.md). Modifié : docs/README.md. Code : voir l’entrée « Racine absente et listing non ouvert ».
- **Décision de Louis (25/12) : la documentation utilisateur est en Markdown dans le dépôt.** Les neuf chapitres ont une première version.
- **Pour Codex : un lot qui change un écran décrit dans `docs/utilisateur/` met à jour la page et ses captures.**
- Vérifié sous Linux, dans la fenêtre : ouverture, maillage et génération de la poutre (gabarits de cartes d’essai) ; pages Vue 3D et Courbes avec d’autres fichiers. Non vérifié : Windows, Starter, Engine, conversions.
- Constats en écrivant le chapitre 1, corrigés dans la même PR : sans Notepad++, une boîte « Ouverture impossible » suit un Starter réussi ; si la racine 1 n’existe pas, un nouveau projet va dans `exemples` (hub_actions.creer_projet prend la première racine présente). etat_versions v3.92.
- **Louis publiera la 8.0 une fois la documentation rédigée et le dépôt nettoyé.** `VERSION` passe à 8.0 dans cette PR ; étiquette `v8.0`, qui publie aussi le serveur. etat_versions v3.94.
- Les chapitres 3 à 9 sont écrits d’après les textes de l’interface et les guides de `collaboration/` ; captures prises sous Linux.
- Prochaine action : relecture et essais Windows par Louis.

## 2026-12-25 — Claude — M10, écrasement de tube — calculé, conforme

- Branche `claude/project-thread-7lm7is` → `main`, base `a6e6715`. Nouveau : `exemples/Demonstrations/Ecrasement de tube/`. Modifiés : creer_etudes 1.10, test_hub_demonstrations 1.10, docs/demonstrations.md 1.13, ROADMAP, docs/etat_versions v3.86. Aucun module de SimulHub modifié.
- Écrasement axial choisi : une théorie existe (Alexander, Abramowicz-Jones). Solides, car les coques ne sont pas commencées.
- Tube balayé suivant son axe : en révolution, le profil est découpé en quadrangles trop irréguliers.
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre, avec des gabarits d’essai ; calcul axisymétrique séparé (69 kN pour le tube entier, théorie 48 à 76 kN).
- Réserve : le contrôle 3D qui relit le .rad donne 51 ou 85 kN selon la raideur anti-sablier choisie. Il confirme les plis, pas l’effort.
- Non vérifié : Windows, vrai catalogue CFG, Starter, Engine.
- 25/12, premier calcul de Louis : **pas d’auto-contact** à 60 mm. À sa demande, course portée à 75 mm (5 ms). Les calculs séparés prévoyaient le contact dès 21 à 28 mm : écart non expliqué, T01 ou capture demandés. etat_versions v3.87.
- 25/12, capture de Louis : le tube se tasse (rayon et épaisseur en hausse) et ne fait qu’un grand pli. Forme retrouvée par un calcul séparé quand la stabilisation de flexion d’un élément à un point reste élastique. Tube passé en Isolid 17, Icpre 1. **Le choix automatique (Isolid 24) peut donc mal convenir à la flexion plastique** ; à confirmer par le calcul de Louis avant d’en tirer une règle. etat_versions v3.88.
- 25/12 : **version en Isolid 17 calculée et acceptée par Louis.** Valeurs non transmises. À proposer : avertir quand Isolid 24 est utilisé avec un matériau plastique en flexion. etat_versions v3.89.
- 25/12, T01 de Louis relu : effort moyen 17,2 kN sur le quart, 1 288 J, pic 25,0 kN (attendu 17,1 kN, 1 280 J, environ 25 kN). **Conforme.**
- **Décision de Louis (25/12) : avertir quand un métal plastique est sur des éléments à un point.** ER6 dans hub_export_rad 1.18, montré par hub_gui_definitions 1.15. Aucun refus, choix automatique inchangé. etat_versions v3.90.
- PR 103 fusionnée le 25/12. **Décision de Louis (25/12) : M10 est clos.** Tube épais sous pression écarté, car il apporte peu ; masse sur ressort proposée, non retenue.
- Prochaine action : aucune pour M10.

## 2026-12-25 — Claude — Page Études en trois colonnes — en revue

- Branche `claude/project-thread-a7vjw8` → `main`, base `a6e6715`. Demande de Louis. Nouveau : `bureau/hub_gui_liste_etudes.py`. Fichiers partagés : hub_gui 7.5 (G39), hub_gui_etude 1.5, hub_carte 1.3, hub_theme 1.10, hub_etat 1.7 (E10, E11), hub_reglages 1.16, catalogue anglais, docs/etat_versions v3.85.
- **Décision de Louis (25/12) : projets, études du projet, étude, sur trois colonnes.** La taille de la carte du pipeline importe peu : ses blocs descendent à 70 px.
- **E10 réécrit : l'avancement ne compte que le tronc et les branches utilisées.** Une étude terminée ne suggère plus de phase (E11).
- **Pour Codex : `fenetre.arbre` n'existe plus.** Lire `fenetre.listes` (chemin(), choisir(), actualiser()).
- Tests Linux hors écran, `tests/` un processus par fichier : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Essayé avec 14 projets et 117 études fictives. Windows non essayé.
- Prochaine action : essai par Louis sous Windows.

## 2026-12-25 — Claude — M10, traction jusqu’à rupture — calculée, conforme

- Branche `claude/project-thread-7lm7is` → `main`, base `03a4a5a`. Nouveaux : `exemples/Demonstrations/Traction jusqu a rupture/`, `outils/demonstrations/42CrMo4.json`. Modifiés : creer_etudes 1.8, test_hub_demonstrations 1.8, materiaux_demonstration.json, docs/demonstrations.md 1.9, ROADMAP, docs/etat_versions v3.81. Aucun module de SimulHub modifié.
- **Louis fournit l’éprouvette et la fiche 42CrMo4, et accepte leur publication (25/12).** La CAO n’est pas dessinée par le script : il reprend celle qui est livrée.
- Têtes pilotées par /RBE2 en Z seulement : un /RBODY lierait aussi X et Y, déjà bloqués par les symétries.
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre, avec des gabarits d’essai ; .rad relu par un calcul 3D explicite indépendant (36,5 kN sur le quart, rupture vers 5,2 mm).
- Non vérifié : Windows, vrai catalogue CFG, Starter, Engine. Première /RBE2 destinée à un vrai Starter.
- 25/12, essai de Louis : le calcul tourne, mais **pas de rupture** à 6,3 mm. À sa demande : course de 10,9 mm, striction raffinée (0,3 mm), mass scaling admis (essai quasi statique). La CAO est coupée en trois tronçons collés, car un balayage a des couches égales. Contrôle 3D indépendant sur le nouveau .rad : rupture à 5,4 mm, ou 6,0 mm avec un critère 25 % plus tolérant. Écart avec OpenRADIOSS non expliqué. etat_versions v3.83.
- 25/12, second calcul de Louis (T01 relu par Claude) : **rupture entre 5,5 et 5,7 mm**, 36,5 kN au maximum, conforme aux calculs indépendants (36,5 kN ; 5,4 à 6,0 mm).
- Même PR, à la demande de Louis : le `.csv` des courbes est rangé dans `resultats/csv` (sortie « voisin », exception A10 dans hub_actions). etat_versions v3.84.
- PR 101 fusionnée le 25/12. Prochaine action : Louis confirme sous Windows que le `.csv` arrive dans `resultats/csv`.

## 2026-12-25 — Claude — M10, assemblage mécanique : levier sur pivot — calculé, conforme

- Branche `claude/project-thread-7lm7is` → `main`. Nouveau : `exemples/Demonstrations/Levier sur pivot/`. Modifiés : creer_etudes 1.7, test_hub_demonstrations 1.7, docs/demonstrations.md 1.8, ROADMAP, docs/etat_versions v3.79.
- **Décision de Louis (25/12) : mettre une articulation pivot dans cette démo**, pour essayer les liaisons, jusque-là reportées. Première /PROP/TYPE45 destinée à un vrai Starter ; les autres articulations restent non essayées.
- 25/12, essai de Louis au Starter : erreur 1768. **Une /PROP/TYPE45 s’attache à un nœud secondaire du /RBODY, jamais au nœud maître.** Corrigé dans l’export (AR6, ER5), avec /IOFLAG pour les historiques de rotation. etat_versions v3.80.
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre, avec des gabarits d’essai ; .rad relu par un calcul par éléments finis indépendant (1 500 N sur la butée).
- Non vérifié : Windows, vrai catalogue CFG, Starter, Engine.
- 25/12, calcul de Louis (T01 relu par Claude) : **conforme**, 1 500 N sur la butée, paliers immobiles, bout à −0,305 mm. La raideur de blocage du pivot était vide : l’Engine l’a acceptée. Les forces du T01 sont des impulsions, à dériver (guide corrigé).
- Prochaine action : aucune pour cette étude.

## 2026-12-24 — Claude — M10, compression d’un élastomère — en revue

- Branche `claude/project-thread-7lm7is` → `main`, base `a3a81da`. Nouveau : `exemples/Demonstrations/Compression elastomere/`. Modifiés : creer_etudes 1.4, test_hub_demonstrations 1.4, materiaux_demonstration.json, docs/demonstrations.md 1.4, ROADMAP, docs/etat_versions v3.75. Aucun module de SimulHub modifié.
- **Décision de Louis : on part de zéro, sans la première campagne.** Son écart hyperélastique reste inexpliqué ; ce cas, qui a une solution exacte, permettra de le voir s’il existe encore.
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre avec des gabarits d’essai ; .rad relu par un calcul explicite indépendant.
- Non vérifié : Windows, vrai catalogue CFG, Starter, Engine.
- 25/12, essai de Louis : divergence dès la fermeture du contact. **TYPE25 entre un corps souple et un corps raide : mettre Istf = 4** ; le défaut prend la raideur du côté principal. Étude refaite à sa demande avec deux plateaux (quart de modèle, hauteur entière). etat_versions v3.76.
- 25/12 : Louis a recalculé la version à deux plateaux et l’accepte (valeurs non transmises). etat_versions v3.77.
- **Décision de Louis (25/12) : Istf = 4 dans le contact livré, nommé pour la démo.** Contact ajouté à `contacts_courants.json` 1.1, le type générique reste vide. etat_versions v3.78.
- Prochaine action : assemblage mécanique (contacts seulement).

## 2026-12-24 — Claude — M10, bille sur plaque — en revue

- Branche `claude/project-thread-7lm7is` → `main`, base `0a47c15`. Nouveau : `exemples/Demonstrations/Bille sur plaque/`. Modifiés : creer_etudes 1.1 (DM6), test_hub_demonstrations 1.1, materiaux_demonstration.json (matériau plastique), docs/demonstrations.md 1.1, ROADMAP, docs/etat_versions v3.72. Aucun module de SimulHub modifié.
- **Décision de Louis : quatre démonstrations, poutre, bille, élastomère, assemblage.** Les autres idées (traction à rupture, tube épais, écrasement) se décideront plus tard.
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre avec des gabarits de cartes d’essai ; .rad relu par un calcul explicite indépendant, force à 5 % de Hertz.
- Non vérifié : Windows, vrai catalogue CFG. Installeur 1.4 non compilé ici.
- Correction après essai de Louis : les matériaux livrés n’avaient pas de profil, donc une loi vide à l’import et LAW1 par défaut dans une étude. **Tout matériau livré porte sa loi** (test DT4). etat_versions v3.73.
- **Décision de Louis (24/12) : chaque démonstration se lance sans manipulation.** Plaque plastique seule ; l’installeur pose les bibliothèques de départ (IS5, SimulHub.iss 1.4). Une nouvelle démo ajoute ses matériaux et contacts à `bibliotheques/` (test DT6). etat_versions v3.74.
- Louis a calculé la bille : « le modèle marche nickel ».
- Prochaine action : compression d’un élastomère (dossier de la première campagne attendu).

## 2026-12-24 — Claude — Scan automatique des études — en revue

- Branche `claude/project-thread-7p1o52` → `main`, base `17cde64`. Demande de Louis. Fichiers partagés : hub_gui 7.3 (G38), hub_gui_etude 1.4, hub_gui_reglages 1.7, hub_core 4.15, hub_reglages 1.15, catalogue anglais, docs/etat_versions v3.71.
- La page Études est relue en y revenant et toutes les 15 s (réglable, 0 = désactivé), dans un fil séparé.
- **Pour Codex : la vue de l'étude peut être reconstruite sans geste de l'utilisateur.** Ne pas garder de référence à un widget de `fenetre.vue` ; une boîte ou un menu ouvert suspend le scan (G38 c). Tout nouveau chemin qui change `projets` ou `config` passe par `rafraichir()`.
- Tests Linux hors écran, `tests/` un processus par fichier : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Windows non essayé.
- Prochaine action : essai par Louis sous Windows.

## 2026-12-24 — Claude — Feuille de route : modélisation axisymétrique — en revue

- Branche `claude/project-thread-oq6q4t` → `main`, base `0a47c15`. Demande de Louis. Documents seulement : ROADMAP et ce journal. Aucun code, aucun test lancé.
- Lot inscrit, **pas commencé** ; date et priorité à fixer avec Louis. Exigences de Radioss lues dans l’aide Altair, rien n’a été essayé au solveur.
- Prochaine action : quand Louis ouvrira le lot, vérifier d’abord les contacts possibles en 2D.

## 2026-12-24 — Claude — M10, poutre en flexion — en revue

- Branche `claude/project-thread-7lm7is` → `main`, base `17cde64`. Nouveaux : `exemples/Demonstrations/Poutre en flexion/`, `bibliotheques/materiaux_demonstration.json`, `outils/demonstrations/creer_etudes.py`, `tests/test_hub_demonstrations.py`, [docs/demonstrations.md](../docs/demonstrations.md). Documents : ROADMAP, README, docs/etat_versions v3.70. Aucun module de SimulHub ni format modifié.
- **Règles des études livrées (DM1–DM5 du script) : sélections sur des faces et des sommets CAO seulement, jamais sur des nœuds ou éléments ; aucun .rad livré ; valeurs théoriques calculées dans le script.**
- Vérifié sous Linux : étude ouverte, maillée et générée dans la fenêtre, avec des gabarits de cartes d’essai ; .rad relu par un calcul par éléments finis indépendant, flèche à 0,7 % de la théorie.
- Non vérifié : Windows, vrai catalogue CFG, Starter, Engine.
- Constat : une section rectangulaire balayée est maillée en quadrangles irréguliers. Grille réglée non prévue, à proposer à part.
- Prochaine action : calcul de la poutre par Louis, puis bille sur plaque.

## 2026-12-24 — Claude — Essais Windows de Louis : M2, M4 et relecture M7 — en revue

- Branche `claude/project-thread-90mfl8` → `main`, base `8a94dc3`. Documents seulement : ROADMAP, docs/etat_versions v3.69. Aucun test relancé. PR 91 et 92 fusionnées.
- **M2 validé** : STEP remplacé par une version renumérotée avec une pièce percée. **M4 vérifié**, sans les rotations.
- **M7 : .rad relus par Louis, aucun calcul lancé.** Ne pas présenter mass scaling, AMS, historiques et sections comme validés au solveur.
- Prochaine action : calculs de M7, puis liaisons quand Louis le voudra.

## 2026-12-24 — Claude — Installeur, solveur OpenCourant en option — en revue

- Branche `claude/project-thread-xoneb9` → `main`, base `8a94dc3`. Demande de Louis. Fichiers partagés : hub_core 4.14 (I26), hub_config.ini 4.22, catalogue anglais, README, docs/etat_versions v3.68. Nouveaux : coeur/hub_telechargement 1.0, installer_outil.py 1.0, test_hub_telechargement 1.0. SimulHub.iss 1.3 (IS4).
- **Pour Codex : la source d'un programme à télécharger est une section `[telechargement:<dossier>]` du .ini, jamais une adresse dans le code.** OpenCourant ne garde que trois releases : une adresse figée cesse de répondre.
- Tests Linux, Qt et VTK hors écran, `tests/` un processus par fichier : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Essai sur un poste Windows de GitHub (run 51606536246), installation silencieuse : solveur `latest-20261011` posé, Starter de l'étude exemple à 0 erreur et 0 avertissement, désinstallation propre.
- Non vérifié : assistant à l'écran, message d'échec, Engine, poste de Louis.
- Prochaine action : essai du setup.exe par Louis.

## 2026-12-24 — Claude — M4, repères locaux par O, X, Y — en revue

- Branche `claude/project-thread-90mfl8` → `main`, base `4e9aee5` (PR 91 fusionnée). Fichiers : hub_reperes 1.2 (RL6), hub_fichier_modele 3.6 (MF17), hub_gui_reperes 1.3, test_hub_reperes 1.2, catalogue anglais, REPERES.md, docs/etat_versions v3.67.
- **Décision de Louis : les trois points sont O, X, Y et la normale Z' en découle** (avant : O, Y, Z).
- **Pour Codex : `repere` a deux formes.** Un dictionnaire O, X, Y (nouveau, format .shm 9) ou une liste, qui reste O, Y, Z. Passer par `hub_reperes.base`, ne jamais lire les points directement.
- Tests Linux, `tests/` et RadEdit : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Windows et Starter non essayés.
- Prochaine action : Louis reprend M4 (repères et translations).

## 2026-12-24 — Claude — M4, repères locaux visibles — en revue

- Même branche et même PR que l'entrée suivante. Fichiers : hub_vue_geometrie 1.8 (VG15), hub_reperes 1.1 (RL5), hub_gui_reperes 1.2 (RL4), hub_gui_geometrie 1.21 (GG29), test_hub_reperes 1.1, test_hub_geometrie (compte de lignes), catalogue anglais, REPERES.md, docs/etat_versions v3.66.
- Défaut signalé par Louis pendant M4 : aucun trièdre n'était dessiné. Les repères sont maintenant dans la vue et dans l'arbre Géométrie. Cartes du Starter et format .shm inchangés.
- **Pour Codex : la branche se déduit du modèle.** Une nouvelle famille de lignes portant la clé `repere` doit être ajoutée à `hub_reperes.recenser`.
- Tests Linux, Qt et VTK hors écran, `tests/` et RadEdit : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Windows non essayé.
- Prochaine action : Louis reprend M4 (repères et translations).

## 2026-12-24 — Claude — Essais Windows de Louis : maillage et contacts — en revue

- Branche `claude/project-thread-90mfl8` → `main`, base `762934b`. Documents seulement : ROADMAP, docs/etat_versions v3.65. Aucun test relancé.
- Essayés par Louis sans défaut signalé : maillage par pièce, révolution, hexas / tétras, conversion VTKHDF d'un titre accentué, partie contacts de M6.
- **Décision de Louis : les essais des liaisons (corps rigides, articulations, ressorts) sont reportés**, avec les rotations de M4 qui en dépendent. Ces fonctions restent non validées : ne pas les présenter comme sûres.
- La PR 90 (LPRONY avec LAW70) est fusionnée. Prochaine action : M4 (repères et translations), puis M7 et M2.

## 2026-12-24 — Claude — M5, premier Starter réel — en revue

- Branche `claude/project-thread-90mfl8` → `main`, base `2b5a59c`. Fichiers : hub_export_rad 1.16 (ER4), rad_materiaux_lois.toml 0.8 (descriptions), test_hub_materiaux_cfg 1.1, catalogue anglais, MATERIAUX.md 1.1, ROADMAP, docs/etat_versions v3.64. Aucune carte écrite ne change.
- Essai de Louis sous Windows : 32 combinaisons, 0 erreur, 9 avertissements, tous expliqués dans [MATERIAUX.md](MATERIAUX.md).
- **Pour Codex : LAW70 n'accepte pas Ismstr 10, donc pas /VISC/LPRONY.** L'export le dit et conseille PRONY.
- Tests Linux, `tests/` et RadEdit : seul échec, le guide anglais MISE_A_JOUR, déjà présent sur `main`. Engine non exécuté.
- La PR 89 (« Temps affiché » automatique) est fusionnée.
- Prochaine action : guide complémentaire de Louis, puis M6, M4, M7 et M2.

## 2026-12-24 — Claude — « Temps affiché » rempli d'office, premiers essais Windows de Louis — en revue

- Branche `claude/project-thread-90mfl8` → `main`, base `3e72dfa`. Fichiers : vue3d/hub_temps 1.0 (nouveau), hub_gui_vue3d 2.8 (U27), test_hub_temps 1.0 (nouveau), catalogue anglais, ARCHITECTURE, docs/etat_versions v3.63, feuille de route. Aucun changement du .shm ni de la conversion.
- Défaut : le `.vtkhdf` porte le numéro du pas (« t = 54 » pour 0,00054 s). Choix de Louis : garder la conversion et remplir origine, échelle et unité à l'ouverture, d'après les fichiers du calcul. **Pour Codex : `Steps/Values` reste un indice.**
- Essais de Louis sous Windows : **M9 validé** (« ok M9 c'est bon »). **M8, cas `M8_transition`** : Starter 0 erreur et 0 avertissement, Engine terminé normalement (91 665 cycles), erreur d'énergie de 0,1 % au plus. À 0,00054 s : 0,0104 mm pour 0,0103 attendu, 105 à 112 MPa en partie courante pour 108 attendus.
- Limites observées sur M8 : jusqu'à 126 MPa sur quelques éléments près de l'interface ; les 144 plus petits pas de temps listés par le Starter sont tous sur des pyramides.
- Tests : Linux, Qt et VTK hors écran, `tests/` un processus par fichier : un seul échec, déjà présent sur `main` (`docs/serveur/MISE_A_JOUR.en.md` traduit la 2.2, le français est en 2.3). Windows non essayé.
- Prochaine action : M5 dans un vrai Starter, puis guide complémentaire, M6, M4, M7 et M2.

## 2026-12-24 — Codex — Audit post-intégration — publié

- Demande de Louis : ajouter directement à main, sans PR, le [rapport d'audit post-intégration](../docs/historique/AUDIT_POST_INTEGRATION.md). Audit du commit `1398d7e`, publication depuis `c070f4c` ; les changements intermédiaires portent sur la préversion 8.0-pre1 et son installation, pas sur les modules audités.
- M8 considéré implémenté pour les solides ; vérifications Starter/Engine et essais utilisateur encore requis. Liste de travaux résiduels M8-R1 à R8 et proposition F1–F4 pour la maturation. Pas de changement de périmètre décidé ni d'affectation nouvelle.
- Documents uniquement : rapport et index de collaboration. Aucun test applicatif relancé, aucune modification de code.

## 2026-12-22 — Claude — Installeur de la préversion 8.0 — en revue

- Branche `claude/project-thread-1buoxk` → `main`, base `1398d7e`. Demande de Louis : la release `pre_v8` n'a pas produit d'installeur.
- Cause : `VERSION` disait encore 7.5, le contrôle WI1 a refusé l'étiquette `pre_v8`. `VERSION` passe à `8.0-pre1`, à publier sous l'étiquette `v8.0-pre1`.
- images.yml 1.4 : une étiquette à tiret ne redéploie pas le serveur. **Pour Codex : une version s'écrit d'abord dans `VERSION`, puis dans l'étiquette.**
- Essai sur un poste Windows de GitHub (run 51199442023) : setup.exe construit et installé en silence, paquets pip dont Gmsh 5.0.0 chargés, un cube maillé, SimulHub encore ouvert après 25 s (affichage hors écran). Poste de Louis non essayé.
- Reste ouvert : VS4 ignore le suffixe, donc un poste en `8.0-pre1` ne se verra pas proposer `8.0`. Décision de Louis attendue.

## 2026-12-22 — Claude — Nettoyage du dépôt — en revue

- Branche `claude/project-thread-s6a2v2` → `main`, base `10efdfb`. Demande de Louis. Aucun module de l'application modifié.
- **Pour Codex : les branches `gpt6/chantier-preprocesseur` et `gpt6/integration-preprocesseur` n'existent plus (tout est dans `main`). Partir de `main` et y ouvrir les PR.** `deploiement` reste, elle sert au serveur.
- Cinq restes supprimés dans `outils/`, trois consignes terminées (M6/M7, finalisation M6, M8/M9) rangées dans `docs/historique/`. Détail dans docs/etat_versions v3.61.
- Tests : Linux, Qt et VTK hors écran, un processus par fichier, `tests/` et RadEdit : 2844 réussis, 19 ignorés, aucun échec. Windows non exécuté. Prochaine action : revue de Louis.

## 2026-12-22 — Claude — Intégration du chantier à main, à la demande de Louis

- Branche `claude/project-thread-j9czi8` → `main`, base `014c115` (chantier, PR 84 comprise), plus `gpt6/integration-preprocesseur` (PR 56) et `main`. Louis veut faire ses essais pratiques dans SimulHub après la fusion.
- Fichiers : hub_theme 1.9 et test_hub_theme 1.2 (correctif du thème de la PR 56, absent du chantier), docs/etat_versions v3.60, feuille de route. Conflits limités aux en-têtes, à la documentation et à hub_maillage (version 1.3 du chantier gardée). Aucun changement du .shm.
- Linux, Qt et VTK hors écran, Gmsh réel : suites `tests/` et RadEdit sans échec. Windows, Starter et Engine non exécutés sur cet arbre.
- **Pour Codex : partir de `main` à jour, qui contient tout le chantier.** La branche `gpt6/chantier-preprocesseur` n'est pas supprimée.

## 2026-12-22 — Claude — Test de l'étude exemple : autres projets tolérés — en revue

- Branche `claude/exemple-autres-projets-1797975453` → `gpt6/chantier-preprocesseur`. Fichiers : test_hub_etude_exemple 2.1, docs/etat_versions v3.59. Aucun module de l'application modifié.
- Après la PR 82, la suite termine sous Windows en 3 min 10 (2072 passés, 42 ignorés). Restaient 13 erreurs : la fixture exigeait que `exemples/` ne contienne que le projet exemple ; Louis y a un projet « test2 ». Le projet est maintenant cherché par son nom.
- Linux : test_hub_etude_exemple 21 passés (dont 1 nouveau).

## 2026-12-22 — Claude — Suite de tests sous Windows : blocage de plusieurs heures — en revue

- Branche `claude/tests-windows-blocage-1797974632` → `gpt6/chantier-preprocesseur`, base `3b12c21`. Fichiers : tests/conftest.py 1.2, pytest.ini 1.2, test_hub_config_serveur 1.4 (copie exacte de la PR 56), test_hub_vtkhdf 1.2, test_hub_gui_vue3d 1.10, test_hub_maillage 1.3, test_hub_cas_reference 1.1, test_hub_boites_modales 1.0 (nouveau), docs/etat_versions. Aucun module de l'application modifié.
- Cause : les fenêtres des tests s'accumulaient jusqu'à la fin de la session ; à test_hub_gui.py, 38 000 widgets repassés à chaque application du thème. Toute la suite dans un seul processus : plus de 25 min sous Linux, des heures sous Windows.
- **Pour Codex : conftest détruit désormais les fenêtres de premier niveau créées par chaque test, et fait échouer un test qui ouvre une boîte modale non remplacée (QMessageBox, QDialog.exec, QFileDialog...).** Une fixture partagée (module, classe, session) ne doit donc pas créer de fenêtre ; un test qui attend une boîte doit la remplacer (monkeypatch).
- Linux, toute la suite dans un seul processus : 2118 réussis, 16 ignorés, aucun échec, 1 min 54. Windows non essayé.

## 2026-12-22 — Claude — Correctif, révolution complète d'une section carrée — en revue

- Branche `claude/project-thread-90mfl8` → `gpt6/chantier-preprocesseur`, base `afa910b`. Fichiers : ouvrier_gmsh 1.13 (OG20), test_hub_geometrie 1.15, docs/etat_versions. Aucun changement du .shm, du .npz ni de l'interface. **Pour Codex : ce lot touche la révolution des PR 59 et 60, OG17 et OG18 sont conservées.**
- Défaut : un quart d'anneau isolé de section carrée restait un quart malgré « Faire le tour complet ». Le balayage automatique de Gmsh décale les nœuds intérieurs d'une coupe (0,04 mm sur 10 × 10), donc les copies ne se raccordent pas.
- Correction : ces pièces sont remaillées une fois en refaisant le secteur depuis sa coupe (OG17). La tolérance de raccord ne change pas. Les secteurs déjà raccordés gardent leur maillage.
- Essai Linux, Gmsh 5.0.0, 30 anneaux (cinq sections, trois tailles, quarts et sixièmes) : 17 complétés avant, 30 après. Suite `tests/` sous Linux : seuls les 2 échecs connus de test_hub_config_serveur. Windows et solveur non essayés.
- Prochaine action : revue, puis étape B du guide d'essais de Louis sur une pièce réelle.

## 2026-12-22 — Claude — M5, matériaux vérifiés sur les CFG réels — en revue

- Branche `claude/project-thread-66q4eo` → `gpt6/chantier-preprocesseur`, base `afa910b`. Demande de Louis : il étend au M5 l'usage des CFG publics d'OpenCourant. Aucun .cfg copié.
- Fichiers : radcoeur (rad_materiaux 0.10, rad_materiaux_lois.toml 0.7, rad_cartes 0.8, rad_unites 0.4, rad_edition 0.12), hub_export_rad 1.15, rad_gui de RadEdit 0.23, catalogue anglais, test_hub_materiaux_cfg (nouveau). Aucun changement du .shm ni du format de bibliothèque.
- Corrigé : /VISC introuvables, /BEGIN 2025 avec des cartes 2026, viscosités de LAW33 facultatives à tort, refus du Starter non annoncés, LPRONY sans effet avec LAW70. [Couverture, défauts et limites](MATERIAUX.md).
- **Pour Codex :** l'export natif écrit désormais /BEGIN à la version du catalogue (2026). Une carte écrite à la main doit être valable à cette version.
- Tests : Linux, Python 3.13, Qt et VTK hors écran. `tests/` : 2117 réussis, 6 ignorés, 2 échecs déjà connus de test_hub_config_serveur. RadEdit : 724 réussis, 3 ignorés. Windows, Starter et Engine non exécutés.
- Prochaine action : passer dans un Starter le fichier d'essai fourni à Louis (un cube par combinaison).

## 2026-12-22 — Claude — M8 phase 2, transitions hexas / tétras — en revue

- Branche `claude/project-thread-bttq7c` → `gpt6/chantier-preprocesseur`, base `64dd8e9`. Louis a confié la fin de M8 à Claude. **Pour Codex : ne pas reprendre la phase 2.**
- Fichiers : ouvrier_gmsh 1.12 (OG19), hub_maillage_pieces 1.2, hub_lanceur 1.6, catalogue anglais, test_hub_m8_transitions (nouveau), test_hub_geometrie. Aucun changement du .shm, du .npz ni de l'export.
- Livré : une pièce en hexas peut être collée à une pièce en tétraèdres ; pyramides à l'interface, nœuds communs. Refus clairs au second ordre et en révolution complète. [Détails et limites](ELEMENTS.md).
- Tests : Linux, Python 3.13, Gmsh 5.0.0, Qt et VTK hors écran, suite `tests/` : 2054 réussis, 7 ignorés, 2 échecs déjà connus de test_hub_config_serveur. Windows, Starter et Engine non exécutés.
- Prochaine action : essai Starter de Louis sur le cas fourni. Décision de Louis (22/12) : M8 est clos sur les solides, coques dans un lot à part.

## 2026-12-22 — Claude — Correctif, conversion VTKHDF illisible — en revue

- Branche `claude/project-thread-dta2go` → `gpt6/chantier-preprocesseur`, base `46beb85`. Défaut signalé par Louis. Fichiers : outils/VTKHDF (enveloppe 1.3, copie du convertisseur Kitware), test_hub_vtkhdf, docs/etat_versions. Rien dans mailleur/, bureau/ ni le format .shm.
- Un titre accentué arrêtait le convertisseur, qui sortait quand même avec le code 0. Titres lus en latin-1, échec signalé (code 30), fichier contrôlé avant de prendre son nom final. Une pièce sans élément est écartée.
- Linux, Python 3.13, h5py et VTK : 9 tests réussis dans test_hub_vtkhdf, suite complète non relancée. Accents introduits à la main dans de vraies animations. Windows et animation accentuée issue du solveur non essayés.
- `main` a le même défaut. Prochaine action : essai de Louis sur son calcul.

## 2026-12-22 — Claude — Bibliothèque de contacts livrée — en revue

- Branche `claude/project-thread-esnr66` → `gpt6/chantier-preprocesseur`, base `ff903a7`. Demande de Louis : la bibliothèque de contacts manquait dans la PR.
- Nouveau dossier `bibliotheques/` : `contacts_courants.json`, les six types courants à importer en une fois. Aucun code modifié. La bibliothèque personnelle `rad_contacts.json` reste hors du dépôt.
- test_hub_types_contact réussi, catalogue réel compris. Import non essayé sous Windows, cartes non lues par un Starter.

## 2026-12-22 — Claude — Retouches M9 après essai de Louis — en revue

- Branche `claude/project-thread-w3pqan` → `gpt6/chantier-preprocesseur`, base `ff903a7`. Fichiers : hub_gui_vue3d, hub_gui_modele, hub_gui_geometrie, tests.
- Demandes de Louis : page Modèle sans titre, ses boutons au bout des sous-onglets (U26) ; un clic dans le vide de la vue CAO vide la sélection (GG4), sauf avec Ctrl.
- Linux : 2037 tests réussis, 7 ignorés, 2 échecs connus de test_hub_config_serveur. Windows non essayé.

## 2026-12-22 — Claude — M9, ergonomie et performances 3D — intégré par la [PR 75](https://github.com/Louisu127/simulhub/pull/75)

- Branche `claude/project-thread-w3pqan` → `gpt6/chantier-preprocesseur`, base `d6ece9b`, PR 73 reprise. Consigne [M9_M8.md](../docs/historique/M9_M8.md). [Changements, mesures, limites et essais manuels](ERGONOMIE.md).
- Fichiers : bureau (hub_gui_geometrie, hub_gui_definitions, hub_gui_calcul, hub_gui_edition_cao, hub_gui_proprietes, hub_gui_articulations, hub_theme ; nouveaux hub_gui_bilan, hub_gui_regroupement, hub_gui_arbres), vue3d (hub_vue_geometrie, hub_edition_cao), catalogue anglais, test_hub_ergonomie.
- Rien de modifié dans mailleur/ ni dans le format .shm. Même étude, mêmes deux .rad à l'octet avant et après.
- Pour M8 : le piquage passe par `CapteurIndexe` (hub_edition_cao). Un nouveau type d'élément n'a rien à y ajouter, seul `TYPES` compte. L'ancien piquage désignait souvent un mauvais élément sur les pyramides. Une modification faite pendant un geste passe par `onglet.regroupement`.
- Linux, Python 3.13, Qt et VTK hors écran, Gmsh 5.0.0, suite `tests/` après reprise de la PR 73 : 2030 réussis, 7 ignorés, 2 échecs déjà connus de test_hub_config_serveur. Windows, Starter et Engine non essayés.
- Prochaine action : essais de Louis (liste dans le guide). Suite possible : annuler / rétablir, à cadrer.

## 2026-12-22 — Codex — Refonte des README racine — en revue

- Branche `gpt6/refonte-readme` → `gpt6/chantier-preprocesseur`, base `bd70553`. Refonte complète FR/EN des README racine ; aucun changement métier, installation, M8 ou M9. Fichier commun : journal. La PR 73 est intégrée.
- Présentation centrée sur le produit, pipeline Mermaid bilingue, fonctions pré/calcul/post, installation et démarrage, distinction bureau/serveur, documentation et licences. Limites de validation indiquées ; versions FR 1.38 / EN 1.32 synchronisées.
- Vérification des liens relatifs (LICENSE confirmé sur GitHub), des en-têtes par les lecteurs du test de traduction, des sections et de la parité des 11 liens du schéma. Pas de rendu Mermaid ni de suite pytest (pytest absent) ; aucun code modifié. Les guides détaillés restent en place.

## 2026-12-22 — Codex — Infrastructure, dépendances et lisibilité — en revue

- Branche `gpt6/dependances-lisibilite` → `gpt6/chantier-preprocesseur`, base `d6ece9b`. Lot indépendant de M8/M9 ; pas de déplacement de code métier ni de changement du format .shm.
- Manifestes pip standardisés : `requirements.txt` à la racine (alias historique conservé), serveur existant et RadEdit web. Contraintes inchangées ; installateur, réparation et mise à jour adaptés, y compris restauration vers un manifeste ancien. Documentation dans [docs/](../docs/README.md), README FR/EN alignés sur le pipeline natif et la branche CalculiX distincte.
- Tests Linux : 12 tests ciblés, 11 réussis, 1 ignoré Windows ; catalogue anglais et compilation vérifiés. Lecture pip des deux manifestes bureau identique. Windows, Docker, installation réelle et suite pytest non exécutés.
- Le graphe GitHub dépend de la branche par défaut et de son activation ; aucune fusion main ni activation automatique de Dependabot.

## 2026-12-22 — Coordination — M9 confié à Claude, M8 phase 2 à Codex

- PR 71 et 72 intégrées ; cible `80e5689`. [Mission M9 et contrats partagés](../docs/historique/M9_M8.md) ; départ de la tête actuelle du chantier, branches indépendantes et PR par milestone.
- Coordination documentaire uniquement. M9 traite les parcours et les performances d'affichage ; M8 garde le maillage, les connectivités, les formulations et l'export. Validation Louis indispensable avant main.

## 2026-12-22 — Codex — Rapprochement PR 71 après M6 (PR 72)

- Cible `d7c7c78`. Conservation des deux lots dans les cinq fichiers en conflit : en-têtes de hub_gui_geometrie et hub_export_rad, journal, feuille de route et catalogue anglais. Versions 1.18 et 1.14 respectivement.
- Sur l'arbre rapproché : 74 tests ciblés, 72 réussis et 2 ignorés ; contrôle ponctuel VTK du diagnostic M6 sur la pyramide M8 (orientation des cinq faces, volume et distance signée) réussi. Catalogue anglais et compilation vérifiés. Pas d'essai Qt/Gmsh, Windows ou solveur ; pytest absent. Pas de nouvelle fonctionnalité ni de fusion vers main.

## 2026-12-22 — Codex — M8 familles solides, phase 1 — en revue

- Branche `gpt6/m8-familles-solides` → `gpt6/chantier-preprocesseur`, base `825a383`.
- Audit des familles solides et support pyramide linéaire en maillage natif, propriétés, affichage et export. Pas de changement des recettes M6 ni du contrat des historiques M7. Fichiers communs : hub_maillage_cao, ouvrier_gmsh, hub_export_rad, hub_proprietes, vue3d, catalogue anglais.
- Livré : pyramide linéaire Gmsh type 7, cinq nœuds persistants, faces et VTK, /BRICK dégénéré symétrique, propriétés SOLID et lecture RAD/INP. Historique .inp refusé pour C3D5. Le blocage des transitions hexas/tétras entre volumes collés reste en place. [Audit et limites](ELEMENTS.md).
- Linux Python 3.12 : 74 tests ciblés, 72 réussis, 2 ignorés ; 7 nouveaux tests dont rendu VTK réel et mixte synthétique. Compilation et catalogue anglais vérifiés. La suite pytest n’a pas pu être lancée (pytest absent), Gmsh et Qt absents ; solveur et Windows non testés.
- Suite après M6 : transitions conformes Gmsh, interactions et Starter réel, puis cadrage des coques et autres familles non volumiques. Aucun changement de format ni de recettes M6. Ne pas fusionner main sans validation Louis.

## 2026-12-22 — Claude — Finalisation M6, 2e partie : liaisons et contrôles — intégrée par la [PR 72](https://github.com/Louisu127/simulhub/pull/72)

- Branche `claude/project-thread-esnr66` → `gpt6/chantier-preprocesseur`, base `825a383` (PR 69 et 70 intégrées).
- Livré : neuf articulations (/PROP/TYPE45) et un ressort-amortisseur (/PROP/TYPE4) entre points de référence, points entraînés par un corps rigide, contrôles de cumul des /INTER/TYPE2 et des mouvements imposés, estimation des jeux et pénétrations, mise à jour d’un contact quand sa paire de faces change. Couverture et limites dans [CONTACTS.md](CONTACTS.md).
- **Pour Codex** : nouveau format .shm 8, écrit seulement si l’étude contient la clé `articulations` ou une clé `points` dans une liaison rigide. `hub_liaisons.interactions` reçoit un paramètre facultatif `charges`. `interfaces_sorties` et l’export Engine ne changent pas. Aucune sortie TH n’est proposée pour les ressorts.
- Décision de Louis (22/12) : les 13 cartes /INTER écartées sont exclues pour l’instant ; contacts fluides à prévoir plus tard pour les matières explosives.
- Formats des articulations et ressorts écrits d’après la documentation Altair, non lus dans les CFG : l’accès donné par Louis au dépôt OpenCourant ne concerne que les contacts.
- Tests : suite complète Linux, Qt hors écran, 2719 réussis, 9 ignorés, 2 échecs connus de test_hub_config_serveur. Catalogue anglais et compilation vérifiés. Windows, Starter et Engine non exécutés.

## 2026-12-22 — Claude — Finalisation M6, 1re partie : contacts — intégrée par la [PR 70](https://github.com/Louisu127/simulhub/pull/70)

- Branche `claude/project-thread-esnr66` → `gpt6/chantier-preprocesseur`, base `6632c76`. Deux PR au lieu d’une : les contacts d’abord, pour corriger vite l’écriture des recettes ; les liaisons articulées et élastiques, les cumuls et les jeux ensuite.
- Consigne de Louis (22/12) : l’utilisateur choisit un type de contact dans la bibliothèque, modélisé par une ou plusieurs interfaces. CFG réels d’OpenCourant à consulter pour les contacts seulement ; ils ne sont pas recopiés dans le dépôt.
- Défaut corrigé : une recette créée avec un catalogue réel écrivait aussi les lignes facultatives des cartes, ce qui décalait les suivantes. Même origine pour le contact TYPE19 du cas de référence, dont les anciens .rad sont à contrôler.
- Livré : six types courants, choix du type dans la fiche, la vue et l’arbre, choix documentés des options, remarques non bloquantes, protection des types employés. Matrice des 29 cartes dans [CONTACTS.md](CONTACTS.md).
- Aucun changement du format .shm ni de rad_contacts.json. `dc.composer` n’est pas modifié : le contrat `interfaces_sorties` de M7 n’est pas touché.
- M7 (PR 69) rapprochée dans cette branche : hub_export_rad 1.12 garde la mention 1.11 de M7, les deux entrées du journal et le catalogue anglais sont réunis.
- Tests : suite complète Linux, Qt hors écran, catalogue réel compris. Deux échecs connus de test_hub_config_serveur, antérieurs. Windows, Starter et Engine non exécutés.

## 2026-12-22 — Claude — Finalisation M6 — en cours

- Branche `claude/project-thread-esnr66` (repartie de la cible à jour) → `gpt6/chantier-preprocesseur`, base `6632c76`. Consigne [M6_FINALISATION.md](../docs/historique/M6_FINALISATION.md).
- Ordre prévu : inventaire des cartes sur un catalogue CFG réel si Louis peut le donner, contacts TYPE7 et TYPE25 et leurs options, liaisons articulées et élastiques, contrôles de cumul, de jeu et de pénétration.
- Fichiers prévus : hub_liaisons, hub_definitions_cao, hub_export_rad (Starter), rad_contacts, rad_edition, fiches contact et liaison du bureau, tests, catalogue anglais, CONTACTS.md.
- Contrat M7 : accord sur le paramètre facultatif `interfaces_sorties` de `hub_definitions_cao.composer` (nom logique du contact → numéros des /INTER composées) annoncé dans `gpt6/m7-finalisation`. M7 l’ajoute, M6 ne le crée pas de son côté et garde les noms de contacts comme identité logique. M6 ne touche ni hub_calcul, ni hub_gui_calcul, ni les sorties TH.

## 2026-12-22 — Codex — M7 finalisation — en revue

- Branche `gpt6/m7-finalisation`, départ `6632c76`, cible `gpt6/chantier-preprocesseur`.
- AMS global, TH/BRIC, TH/INTER et SECT + TH/SECTIO. Sections manuelles sur sélections de maillage ; coupe par plan reportée. Voir [ENGINE.md](ENGINE.md).
- Contrat avec M6 : `dc.composer(..., interfaces_sorties=...)` renseigne les ID réels des interfaces par nom de contact, sans modifier la signature des recettes ni le format .shm. Préserver ce paramètre optionnel lors de l'intégration de M6.
- 58 tests ciblés, 56 réussis et 2 ignorés (dépendances absentes), dont 9 nouveaux tests. Compilation Python et catalogue anglais vérifiés. Pas d'essai Qt, Windows ni solveur réel dans cet environnement. Ne pas déclarer la validation utilisateur ou physique acquise.
- Le reste des demandes Engine est reporté après main et fiabilisation physique, selon la décision de Louis. Ne pas ouvrir de nouveau lot d'optimisation M7 avant ce jalon.

## 2026-12-22 — Codex — M7, rapprochement après M6

- [PR 68](https://github.com/Louisu127/simulhub/pull/68) intégrée (8e1acde). Rapprochement de la [PR 67](https://github.com/Louisu127/simulhub/pull/67) : conserver les entrées M6 et M7, réunir la feuille de route et le catalogue anglais. Aucun changement de code fonctionnel par rapport aux deux lots.
- Vérification sur l’arbre combiné : 30 tests unittest réussis (M7, export natif, preflight), 2 ignorés ; compilation des modules concernés et catalogue anglais vérifiés. Les suites liaisons, définitions CAO et géométrie nécessitent pytest, absent de l’environnement. Essais Qt et Windows toujours à faire.

## 2026-12-22 — Codex — M7 Engine — en revue

- Branche `gpt6/m7-engine` → `gpt6/chantier-preprocesseur`. Réglages /DT, /DT/NODA, /DT/NODA/CST/0, /STOP, /PRINT et fenêtre/intervalle ANIM ; variables ANIM et TH/NODE supplémentaires, clé facultative `calcul.reglages_engine` (sans changement de numéro .shm). Retour à l'automatique sans carte /DT. Les anciens blocs /DT et /STOP actifs sont protégés contre les doublons. Aucun changement dans les modules M6.
- 42 tests réussis, 3 ignorés (Qt) : unittest M7 (9 réussis), export natif (14), préflight (7), identités (11), bibliothèques (1). Compilation Python et catalogue anglais vérifiés. pytest, PySide6 et Gmsh indisponibles ; suites pytest non exécutées. Le test M7 vérifie aussi la conservation des deux .rad après échec et du Starter lors d'un changement Engine valide.
- Voir [guide M7](ENGINE.md) : cartes et limitations, essai Windows/solveur et localisation de la sortie TH CSV à confirmer avec les exécutables réels, pas de validation physique. Les demandes TH de sections/contacts et les variantes Engine avancées non couvertes restent à coordonner avec M6. Aucune fusion vers main.

## 2026-12-22 — Codex — M7 Engine — en cours

- Branche `gpt6/m7-engine` → `gpt6/chantier-preprocesseur`, base `f7c3390` (PR 66 fusionnée).
- Périmètre : réglages Engine (temps, pas de temps, mass scaling, sorties ANIM/TH), `mailleur/hub_calcul.py`, `bureau/hub_gui_calcul.py`, tests et catalogue anglais. Aucun changement de format .shm ni de contrat de sélection M6 prévu ; préserver les cartes historiques et le Starter.
- Audit TH Windows et limites des tests à consigner. M6 reste réservé à Claude.

## 2026-12-22 — Claude — M6, contacts et liaisons — intégré (PR 68)

- Branche `claude/project-thread-esnr66` → `gpt6/chantier-preprocesseur`, base `f7c3390` (PR 66 intégrée). Consigne [M6_M7.md](../docs/historique/M6_M7.md). Couverture, parcours et limites dans [CONTACTS.md](CONTACTS.md).
- Livré : un rôle de contact reçoit des pièces ou une sélection nommée (faces, nœuds, éléments) depuis la fiche ou le menu 3D ; contact créé depuis une paire de faces du maillage ; recettes composées à blanc dans le bilan ; refus des nœuds liés deux fois par RBODY ou RBE2 ; remarques sur les cumuls avec /INTER/TYPE2 ; recette proposée depuis une carte /INTER du catalogue.
- Contrat .shm : clé facultative `cibles` {rôle: nom de sélection} dans une ligne de contact, écrite seulement si elle sert. Aucun nouveau numéro de format, aucune migration. Un lecteur antérieur voit un rôle vide et refuse de générer ; s’il réenregistre l’étude, la clé est perdue.
- API : `rad_contacts.Affectation.existants`, `attribuer_ids(existants)`, `rad_edition.composer_contact(existants)`, facultatifs. `hub_export_rad.problemes_affectations(selections=)` facultatif. Nouveau module `mailleur/hub_liaisons.py`. `mc.faces_d_elements` filtre les éléments avant l’index, résultat inchangé.
- Aucun changement dans hub_calcul, hub_gui_calcul ni dans l’Engine (M7). Le bilan de Calcul affiche les remarques par `Definitions.avertissements()`, déjà appelé.
- Tests : voir la PR et CONTACTS.md. Suite complète Linux, Python 3.12, Qt hors écran. Deux échecs connus de test_hub_config_serveur (ini bureau et serveur différents), déjà présents avant le lot et adaptés seulement dans la PR 56.
- Non exécuté : Windows, catalogue CFG réel, bibliothèque réelle de Louis, Starter et Engine.
- Documentation rétablie depuis main et l’ancien chantier-mailleur : passages C3D15 (PR 45) de docs/etat_versions.md et du journal Claude. Les versions des lots 54 à 66 restent à lire dans les en-têtes de modules et ce journal.
- Reprise pour Codex : après fusion de M6, fusionner la cible dans M7 et relancer test_hub_liaisons, test_hub_definitions_cao, test_hub_export_rad, test_hub_preflight, test_hub_geometrie et le catalogue anglais. Suite possible après essai : lire Spotflag et les options des cartes avec un catalogue réel.

## 2026-12-22 — Codex — Mailleur, autonomie des réglages — en revue

- Branche `gpt6/mailleur-independance-correctif` → `gpt6/chantier-preprocesseur`, base `bf291dc` ; PR 65 intégrée.
- Les anciennes tailles générales sont remplacées à la réouverture par des tailles automatiques selon la boîte de chaque pièce ; l'ordre et la finesse historiques sont copiés une seule fois. Les fiches format 7 existantes sont conservées. Message de migration, enregistrement explicite. Le parent Raffinements et balayages ne peut plus ouvrir une fiche de pièce ; aucun champ général.
- Les balayages automatiques sont répartis selon les tailles des volumes, sans minimum de groupe imposé à chaque volume. Les faces raffinées et leurs sous-entités conservent la consigne explicite, même sous la taille mini usuelle. La propagation des tailles de bord dans un groupe collé hétérogène est désactivée ; la plus petite taille reste prioritaire sur les entités communes. Le nombre de couches conforme d'une révolution collée reste une contrainte partagée.
- Linux Python 3.12 : 45 tests unittest réussis (autonomie, identités, export, preflight), 1 ignoré Qt ; compilation Python et catalogue anglais vérifiés. Les doubles Gmsh contrôlent les tailles transmises, pas la qualité du maillage. Test Gmsh réel de deux volumes collés et test Qt ajoutés, non exécutés (liaisons Python Gmsh, pytest et PySide6 absentes). Ne pas déclarer la régression validée avant essais de Louis.
- Reste à comparer sur une étude Windows les densités des faces éloignées, l'interface et les balayages des pièces ayant des tailles différentes. Puis M6 contacts et liaisons.

## 2026-12-22 — Codex — Mailleur, autonomie des réglages — en cours

- Branche `gpt6/mailleur-independance-correctif` → `gpt6/chantier-preprocesseur`, base `bf291dc` (PR 65 intégrée).
- Reprendre migration des réglages historiques, fiche d'arbre, bornes Gmsh, raffinements locaux et taille des balayages. Fichiers communs : bureau/hub_gui_geometrie.py, mailleur/hub_maillage_cao.py, hub_maillage_pieces.py, ouvrier_gmsh.py, tests et catalogue.
- Critère Louis : aucun réglage général pilotant les autres pièces. Les interfaces collées restent conformes ; une transition locale de taille est nécessaire. Pas de modification des matériaux ni du format .shm.

## 2026-12-22 — Codex — M5, contrôles des affectations — en revue

- Branche `gpt6/m5-controles-materiaux`, cible `gpt6/chantier-preprocesseur`, base `2aa6b4a`. PR 61 à 64 intégrées.
- Le bilan Vérifier et générer compose à blanc chaque matériau actif dans les unités Mg/mm/s, avec les mêmes choix et surcharges que le Starter. Les identifiants fictifs ne sont pas publiés. Le générateur conserve ses contrôles réels et refuse de remplacer une paire si la composition échoue. Les paramètres et courbes non finis sont refusés explicitement dans le cœur RadEdit partagé.
- Linux Python 3.12 : 40 tests unittest réussis (preflight, export natif, propriétés, bibliothèques et identités), deux indications d'ignorés Qt, compilation Python et catalogue anglais vérifiés. Cas réels CFG, suite pytest des profils et essais bureau Windows non exécutés : dépendances absentes. Aucune validation physique.
- Retour de Louis sur le maillage : un réglage général subsiste et peut supplanter les réglages locaux. Reprise distincte à planifier ; vérifier migration des anciens .shm et bornes/callback Gmsh des groupes collés. Critère : chaque pièce a sa fiche autonome, seuls les nœuds de l'interface conforme doivent imposer une contrainte commune. Le défaut n'est pas corrigé par ce lot.

## 2026-12-22 — Codex — M5, contrôles des affectations — en cours

- Branche `gpt6/m5-controles-materiaux` → `gpt6/chantier-preprocesseur`, base `2aa6b4a` (PR 63 et 64 intégrées). Fichiers communs : hub_export_rad, hub_definitions_cao, rad_materiaux, tests et suivi.
- Objectif : contrôler les cartes matériaux réellement composables avant génération, les unités et les propriétés, sans introduire de validation physique.
- Retour de Louis : réglages généraux de maillage encore présents et susceptibles de primer sur les réglages locaux. Ticket de reprise distinct du lot M5 ; aucune modification du mailleur dans cette branche.

## 2026-12-21 — Codex — Maillage par pièce — conflits PR 63 résolus

- [PR 63](https://github.com/Louisu127/simulhub/pull/63), branche `gpt6/maillage-par-piece` rapprochée de `gpt6/chantier-preprocesseur` (4033cb3). Rotations et profils de matériaux conservés.
- Lecture des formats .shm 6 et 7. Écriture au format 6 pour les rotations seules, 7 si des réglages par pièce sont présents, y compris avec rotations.
- Linux, Python 3.12. 11 tests d'identités et de persistance réussis via unittest, dont un nouveau scénario combiné. Compilation Python et vérification du catalogue anglais réussies. Suite pytest et essais Qt/Gmsh non relancés (dépendances absentes dans cet environnement).
- PR toujours en revue. Aucun changement de la branche cible.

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

## 2026-12-21 — Codex — M4, rotations — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/rotations-rbody). Base d32badd, cible `gpt6/chantier-preprocesseur`. Les PR 58, 59 et 60 sont intégrées.
- Moments, mouvements imposés et vitesse angulaire initiale sur les références RBODY. Modules calcul, définitions, fichier modèle, export, bureau, rad_edition, vue 3D, tests et traductions. Coordonner hub_export_rad et le journal avec M8 (prismes quadratiques).
- [Parcours de vérification](MOUVEMENTS.md). Format 6 pour les études avec rotations. Les références libres, RBE2, RBE3 ou partagées entre plusieurs liaisons actives sont exclues.
- Linux, Python 3.12, PySide6 6.12.1 hors écran. 217 tests ciblés réussis dont 15 nouveaux, 68 sous-tests réussis. Le rendu VTK 9.3.1 a interrompu le premier passage hors écran, relance réussie avec VTK 9.7.3 isolé. Catalogue anglais vérifié.
- RadEdit Legacy, 564 tests réussis, 7 ignorés (Scintilla, bibliothèque et solveur absents). Fusion simulée avec la PR 61 dans une copie isolée, 263 tests et 69 sous-tests réussis sans conflit sur les trois fichiers communs.
- Reste à essayer dans le bureau Windows et à relire le Starter réel. Coordonner la suite de M4 avec le chantier prismes de la [PR 61](https://github.com/Louisu127/simulhub/pull/61).

## 2026-12-21 — Codex — M4, mouvements imposés — intégrés par la [PR 58](https://github.com/Louisu127/simulhub/pull/58)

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

## 2026-12-21 — Codex — M5, profils de matériaux — en revue

- [Comparer le lot](https://github.com/Louisu127/simulhub/compare/gpt6/chantier-preprocesseur...gpt6/profils-materiaux). Départ d32badd, cible `gpt6/chantier-preprocesseur`.
- Bibliothèque JSON, schéma TOML, choix des lois et compléments, surcharges LAW42, tests des cartes et traductions. Fichiers communs avec la PR 62 dans bureau, mailleur, langues et collaboration. Préserver les travaux sur les rotations et les prismes.
- [Guide du profil](../outils/RadEdit/rad_materiaux_format.md). Format 5 uniquement en présence de préférences. Choix copiés dans les nouvelles affectations, valeurs liées à la bibliothèque, aucun nouveau champ .shm. Conversion des axes à la lecture et correction des paramètres locaux à facteur.
- Linux, Python 3.12, PySide6 hors écran, VTK 9.7.3. 234 tests SimulHub ciblés et 52 sous-tests réussis. RadEdit avec Scintilla, 720 réussis et 3 ignorés faute de solveur et bibliothèque réelle. Catalogue anglais vérifié.
- Suite proposée sur le bureau Windows avec une copie de bibliothèque réelle. Vérifier la réouverture, les unités et les cartes sur le catalogue CFG de Louis. Les tests utilisent des gabarits de référence et ne qualifient aucune valeur physique.

## 2026-12-21 — État hérité

- Les PR 54 et 55 sont fusionnées sur la branche de chantier. La PR 56 vers main reste gelée. Toute nouvelle intégration doit reprendre les lots suivants et contrôler les éventuels conflits avec main.
- Campagne utilisateur précédente : six fins normales Starter et Engine, échec de conversion TH sous Windows. Des écarts sur le cas quadratique et le cas hyperélastique restent à investiguer. La cause n’est pas établie.
- Le périmètre a changé après la PR 56. Les modèles de démonstration sont reportés et aucune validation physique automatique n’est exigée. Les critères de conformité des fichiers restent applicables.

