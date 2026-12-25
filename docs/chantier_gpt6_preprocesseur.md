# Chantier GPT-6 — préprocesseur CAO

## Pipeline d'une étude (configuration 4.21)

La vue Études présente la géométrie ou le maillage en tronc commun, puis
les deux parcours indépendants :

- OpenRADIOSS (ligne principale) : Préprocesseur SimulHub → Génération des .rad
  → Starter → Moteur → Conversion des animations et des courbes → Exploitation
  des résultats. Le modèle enregistré est le `.shm`. La génération produit
  directement `_0000.rad` et `_0001.rad`. Les deux conversions de résultats
  restent des phases distinctes avec leurs outils habituels.
- CalculiX : Modèle PrePoMax (`.pmx`) → Calcul CalculiX → Traitement des résultats.

Le double-clic sur un STEP ouvre la page Modèle. PrePoMax et INP2RAD restent
accessibles par **Ouvrir avec…**, notamment pour les anciennes études et les
imports INP. La génération native ne lance aucun convertisseur INP2RAD.
Les fiches des `.rad` conservent RadEdit Legacy comme outil par défaut.

Les identifiants `modele` (PrePoMax), `rad` et ceux du calcul restent inchangés.
La phase `export_inp` n'est plus affichée ; son ancien état reste conservé
sur disque. La nouvelle phase `modele_simulhub` possède son propre statut.
Aucun fichier d'étude n'est déplacé ou modifié par ce changement de pipeline.

## Importer les bibliothèques existantes

1. Dans **Modèle**, ouvrir **Bibliothèques → Matériaux…**. Le menu est
   disponible même sans étude ouverte. Dans une fiche CAO, **Gérer…** ouvre
   le même éditeur.
2. Choisir **Importer…**, sélectionner le fichier `rad_materiaux.json` de
   l’ancienne installation et vérifier les choix en cas de doublon.
   Valider puis cliquer sur **Enregistrer** avant de fermer.
3. Recommencer avec **Bibliothèques → Contacts…** et `rad_contacts.json`.
   Les entrées deviennent disponibles dans les listes de la CAO. L’import
   conserve les affectations du modèle.
4. Par défaut, les fichiers actifs sont dans `outils/RadEdit/`. Si la
   bibliothèque est déjà à cet emplacement, ouvrir l’éditeur suffit.
   Les clés `bibliotheque_materiaux` et `bibliotheque_contacts` de la section
   `[chemins]` permettent aussi de choisir des emplacements partagés.

Sans catalogue CFG, les bibliothèques restent accessibles. Les recettes
de contact peuvent être importées, exportées et enregistrées sans retoucher
leurs lignes. Pour les modifier, les valider et générer les cartes qui les
utilisent, renseigner `cfg_radioss` dans la section `[chemins]` du fichier
`outils/RadEdit/rad_config_local.ini` avec le chemin du répertoire
`hm_cfg_files/config/CFG` de l’installation OpenRADIOSS. Relancer SimulHub.

## Générer un calcul

Dans cette branche, la commande **Générer les deux .rad** écrit directement
les fichiers depuis le maillage Gmsh en mémoire. L'export Abaqus reste une
commande indépendante. Aucun fichier INP n'est nécessaire pour le calcul.

1. Ouvrir le STEP, préparer les sélections nommées et régler le maillage.
2. Dans **Modèle**, affecter les matériaux et les propriétés solides, puis définir
   les conditions, les références, les liaisons et les contacts nécessaires.
3. Dans **Calcul**, choisir un nom court ASCII sans espace, ou laisser le champ
   vide pour reprendre le nom du maillage. Régler la durée, les sorties ANIM
   et la période des historiques. Ajouter les chargements et les suivis.
4. Enregistrer le projet avec Ctrl+S pour conserver les choix dans le fichier
   de travail `.shm`. Mailler ou actualiser un maillage périmé.
5. Ouvrir **Calcul → Vérifier et générer**, puis générer. Pour un calcul nommé
   `flexion`, les deux entrées du solveur dans le dossier du maillage sont
   `flexion_0000.rad` (Starter, modèle) et `flexion_0001.rad` (Engine,
   pilotage du calcul). L'export ne lance aucun exécutable de calcul.

### Contrôles préalables (milestone de fiabilisation)

Le bilan **Calcul → Vérifier et générer** utilise maintenant les mêmes
contrôles du maillage et des affectations que l'export natif. Sont vérifiés
les tableaux de nœuds, connectivités et surfaces, les identifiants de volumes,
les références de pièces maillées, la couverture des matériaux, la présence
des entrées de bibliothèque et la compatibilité des groupes de surface
par pièce avec les BRIC20. Chaque recette de contact active est composée
à blanc, et les nœuds partagés entre liaisons sont recherchés. Le bilan applique les contrôles de propriétés
et de chargements déjà présents et est actualisé après remaillage.
L'analyse de la géométrie du maillage est mise en cache pour le bilan ;
les vérifications sont refaites avant la génération. Une erreur empêche
la publication des fichiers `.rad`, y compris si une paire existe déjà.

Il ne s'agit que des contrôles locaux. Les tests de la milestone en conditions
réelles avec le Starter et l'Engine, les valeurs physiques de référence et
l'analyse des diagnostics du solveur restent à intégrer.

### Conventions et limites

- Format Starter du catalogue des cartes installé (2026 ; 2025 sans catalogue), unités Mg, mm et s. Les forces sont en N, les pressions
  en MPa. Les cinq solides traités sont les tétraèdres à 4 et 10 nœuds, le
  prisme à 6 nœuds écrit comme BRICK dégénéré et les hexaèdres à 8 et 20
  nœuds. Sans affectation, les propriétés SOLID conservent les réglages
  de référence du convertisseur. Isoler les BRIC20 dans leurs propres volumes.
- Le matériau élastique provisoire du Starter de base est réservé aux essais.
  Par défaut, toute pièce maillée doit avoir une affectation active. Les
  options de lois, de rupture et de contact dépendent des bibliothèques
  installées. Une paire de faces de maillage crée deux surfaces.
  **Définir le contact dans Modèle** en fait un contact du Starter ;
  voir [Contacts et liaisons](../collaboration/CONTACTS.md).
- Un seul run explicite. Par défaut, durée 0,001 s, 100 intervalles ANIM et
  période TH de 0,000001 s. Décocher toutes les sorties ANIM pour les couper.
  Vider la période TH pour désactiver les historiques sans demande active.
- Coller deux colonnes temps et valeur, séparées par une tabulation, un espace
  ou un point-virgule. Les temps doivent croître strictement. Le séparateur
  décimal peut être un point ou une virgule. CLOAD applique la valeur à
  **chaque nœud**. PLOAD agit suivant la normale extérieure pour une valeur
  positive sur une sélection de faces orientées. GRAV utilise des mm/s²,
  IMPDISP des mm et IMPVEL des mm/s.
- Les demandes TH/NODE écrivent un numéro de nœud par ligne, y compris pour
  les réactions. Aucune somme automatique des réactions n'est calculée.
- Le contrôle préalable couvre une partie des incohérences. La validation
  finale nécessite le Starter et l'Engine du solveur visé.

### Force distribuée

1. Dans la vue 3D, sélectionner la cible puis choisir **Force distribuée…**
   au clic droit. Si nécessaire, donner un nom à la sélection. On peut aussi
   passer par **Calcul → Ajouter un chargement → Grandeur → Force distribuée (N)**.
2. Choisir l’axe global X, Y ou Z et saisir une courbe de **force totale**
   en newtons en fonction du temps en secondes. Une valeur négative inverse
   le sens de l’effort. L’axe reste fixe pendant le calcul.
3. Choisir la répartition puis valider. La légende 3D indique le pic signé
   de la résultante. Les longueurs des flèches sont symboliques.

**À parts égales entre les nœuds** est le mode par défaut. Une consigne de
120 N sur quatre nœuds distincts donne 30 N par nœud. Avec **Force par nœud**,
la même saisie donnerait 480 N au total. Sur un volume, les nœuds intérieurs
de la sélection participent aussi à la répartition.

**Selon l’aire des faces** convient aux maillages de densité variable.
Choisir uniquement des faces CAO ayant un seul côté maillé par facette.
Chaque nœud reçoit une fraction de la force proportionnelle à son aire
tributaire sur le maillage initial. Les contributions des facettes adjacentes
s’additionnent aux nœuds communs. Pour approcher les faces courbes, le contour
inclut les milieux d’arête et chaque segment forme un triangle avec le
barycentre du contour. Un tiers de l’aire revient à chaque extrémité et le
dernier tiers est réparti également entre tous les nœuds du contour.
Pour une action normale à la surface, utiliser **Pression**.

Le projet conserve la cible, la courbe et le mode de répartition. Les poids
sont recalculés à chaque génération, y compris après remaillage d’une face
CAO. Une sélection par identifiants de maillage périmée doit être réparée.
Dans le Starter, une seule courbe `/FUNCT` contient la force totale. Chaque
groupe de nœuds de même poids reçoit une carte
[`/CLOAD`](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/cload_starter_r.htm)
dont le facteur `Fscale_y` applique ce poids. Sur un maillage irrégulier,
le nombre de cartes peut atteindre le nombre de nœuds ciblés.

### Préparer une étude dans la vue 3D

- Le trièdre XYZ global est visible dans le coin inférieur droit des trois
  vues de bureau (géométrie CAO, modèle maillé, résultats). Il suit la caméra,
  ne participe pas à la sélection et laisse la barre d'échelle au-dessus.


- Utiliser **Choisir** pour passer des faces, sommets et pièces de la CAO
  aux **Nœuds** et **Éléments** du maillage. Ctrl ajoute ou retire une entité.
  **Par numéro** accepte une liste d'identifiants séparés par des espaces ou
  des virgules. Le clic vise les entités visibles. Le clic droit ouvre les
  commandes locales après relâchement sans glisser.
- Nommer la sélection ou utiliser le clic droit pour créer un blocage, une
  vitesse initiale, un chargement ou un historique. Si le choix ne correspond
  à aucune sélection existante, lui donner un nom. Le sous-menu **Modifier**
  retrouve les définitions associées. Vérifier la cible dans la fiche.
- Les éléments choisis alimentent un groupe `/GRBRIC/BRIC`. Le groupe
  `/GRNOD/NODE` réunit leurs nœuds et les autres nœuds choisis, sans
  doublons. Une pression nécessite uniquement des faces de CAO.
- **Masquer**, **Isoler** et **Tout afficher** agissent sur les pièces.
  La coupe X, Y ou Z est une coupe plane en mode CAO. En mode maillage,
  le filtre conserve les éléments entiers du côté choisi selon leur centre.
  La position du curseur est relative à la boîte du modèle. La visibilité
  et la coupe n'excluent aucune pièce du calcul.
- Pour affecter des faces, des nœuds ou des éléments à un rôle, utiliser
  **Affecter les faces ou nœuds choisis**, ou le menu de la vue
  **Affecter à « … »**. La sélection nommée correspondante est créée au
  besoin et reste réparable après un nouvel import.
- Un contact se définit par son **Type de contact**, pris dans la
  bibliothèque. La fiche indique les interfaces qui le modélisent. Si la
  bibliothèque est vide, **Gérer…** puis **Types courants…** en propose six.
  **Importer…** les ajoute en une fois depuis `bibliotheques/contacts_courants.json`.
- Dans la fiche d'un contact, choisir les pièces dans la vue et cliquer
  sur **Affecter les pièces sélectionnées** sous le rôle voulu. La liste de
  ce rôle est remplacée. Les couleurs représentent les rôles de la recette
  sur les pièces concernées. Les paires de faces A et B de l'arbre Maillage
  se visualisent séparément. Ces couleurs ne mesurent pas la pénétration :
  utiliser **Contrôler les jeux** dans la fiche, après le maillage.
- **Ajouter → Articulation ou ressort** relie deux points de référence portés
  par deux corps rigides /RBODY. Si l'articulation n'est pas au centre du corps,
  cocher son point dans les **Points entraînés** de la liaison rigide.
- Sélectionner une condition ou un chargement dans l'arbre pour afficher
  ses symboles. Les butées indiquent les translations bloquées, les rotations
  sont énumérées dans la légende. Les flèches représentent le sens au pic
  absolu de la courbe. Leur longueur est symbolique. L'affichage échantillonne
  jusqu'à 48 positions, indépendamment du nombre de nœuds exportés.
- Les choix par identifiant de maillage portent une empreinte des coordonnées,
  numéros, types, connectivités et affectations de pièces. Si elle change,
  remplacer explicitement la sélection par le nouveau choix avant de générer.
  Pour un projet dont le maillage évolue, privilégier les sélections CAO.

### Propriétés solides et paramètres de l’étude

1. Sélectionner des pièces ou des faces en 3D. Par clic droit, choisir
   **Propriété solide**. La nouvelle ligne reprend les pièces libres.
   **Affecter le choix 3D** remplace la liste. Une pièce ne peut porter
   qu’une propriété active. Une copie est donc initialement désactivée.
2. Choisir la formulation et régler les viscosités et les seuils de suppression.
   Le mode automatique conserve Isolid 24 pour les BRICK et 16 pour les BRIC20.
   Avec un métal plastique, SimulHub avertit si les BRICK n’ont qu’un point d’intégration :
   préférer Isolid 17 pour une pièce qui fléchit ou se plisse. L’avertissement ne bloque rien.
   Pour les volumes uniquement tétraédriques, conserver ce mode et utiliser
   Itetra4 ou Itetra10. Inpts s’applique aux formulations 14 et 16.
   Les seuils de volume, d’élancement et de collapse agissent indépendamment
   du critère de rupture du matériau. Zéro désactive le seuil correspondant.
3. Dans une fiche matériau ou contact, ouvrir **Paramètres de l’étude…**.
   La colonne **Étude** accepte le point, la virgule et la notation scientifique.
   Une cellule vide reprend la valeur de la bibliothèque. Les paramètres
   affichés dépendent de la loi, de la rupture, de la viscosité ou de la recette.
   Désactiver une option écarte ses champs de la génération. Les courbes
   restent dans la bibliothèque. Le changement de matériau ou de recette
   réinitialise ses paramètres locaux.
4. Enregistrer le modèle. Les valeurs et leurs unités sont conservées dans le
   `.shm`. Une unité devenue incompatible bloque la génération. Rouvrir la
   fiche pour vérifier puis remplacer les valeurs concernées. L’export natif
   produit une carte `/PROP/SOLID` par volume, même pour une fiche partagée.
   Le changement d’une propriété seule n’exige aucun remaillage.

Référence du format [Altair Radioss, /PROP/TYPE14 (SOLID)](https://help.altair.com/hwsolvers/rad/topics/solvers/rad/prop_type14_solid_starter_r.htm).
Les contrôles locaux couvrent les types de solides, les unités et les champs
exposés. Vérifier les compatibilités spécifiques des lois avec le Starter.

### Édition manuelle dans RadEdit Legacy

Dans **Calcul → Vérifier et générer**, les boutons **Ouvrir Starter dans
RadEdit Legacy** et **Ouvrir Engine dans RadEdit Legacy** ouvrent le fichier
sur disque avec `outils/RadEdit/rad_gui.py`. Ils deviennent disponibles
dès que le fichier correspondant existe. Enregistrer les retouches dans
RadEdit. Elles restent dans le fichier concerné. Le préprocesseur ne les
réimporte pas dans le projet. Une nouvelle génération repart du modèle
SimulHub et demande confirmation avant de remplacer un fichier retouché.

Les blocs avancés des anciens projets sont conservés dans le fichier
`.shm`. On peut les consulter, les désactiver ou les retirer. Les blocs
actifs sont encore exportés. Contrôler leurs références numériques après
un changement de maillage. Toute nouvelle saisie manuelle passe par Legacy.

### Architecture et contrôles

`mailleur/hub_calcul.py` conserve le paramétrage indépendant de Qt.
`mailleur/hub_export_rad.py` écrit le maillage, résout les groupes et compose
le Starter avec `radcoeur`. Les fichiers sont préparés dans un répertoire
temporaire. L'original de base et les empreintes restent dans `_inp2rad/`
pour la compatibilité avec la page Modèle. Une retouche externe exige une
confirmation et les copies précédentes remplacées vont dans `_radedit/`.
Une erreur de remplacement déclenche une restauration des fichiers déjà
écrits. Ce mécanisme ne protège pas contre une coupure du système.

Les chargements et suivis conservent les noms des sélections et références
dans la clé facultative `calcul` du projet. Les renommages mettent les liens
à jour. Une suppression invalide la cible. Une sélection qui perd des faces
ou des points lors du recalage doit être réparée explicitement.

Tests sans interface graphique depuis la racine du dépôt, avec NumPy et le
convertisseur du dépôt pour la comparaison des connectivités et groupes.

```text
python -m unittest discover -s tests -p test_hub_bibliotheques.py -v
python -m unittest discover -s tests -p test_hub_force_distribuee.py -v
python -m unittest discover -s tests -p test_hub_proprietes.py -v
python -m unittest discover -s tests -p test_hub_export_rad.py -v
python -m unittest discover -s tests -p test_hub_preflight.py -v
python -m unittest discover -s tests -p test_hub_repere_3d.py -v
python -m unittest discover -s tests -p test_hub_modele_identites.py -v
python -m unittest discover -s tests -p test_hub_edition_cao.py -v
```

Avec les dépendances du bureau, compléter par les scénarios de composition
et les tests Qt hors écran.

```text
python -m pytest tests/test_hub_definitions_cao.py tests/test_hub_gui_proprietes.py tests/test_hub_geometrie.py
```

## Principes de conception

1. Le fichier `.shm` reste la source de vérité du prétraitement.
2. Les tags Gmsh sont des références temporaires, pas des identifiants métier.
3. Les définitions physiques doivent référencer des identifiants SimulHub
   persistants ; les tags courants ne servent qu'à l'export.
4. Une correspondance incertaine ne doit jamais être appliquée silencieusement.
5. Les cartes génériques sont décrites par les fichiers CFG OpenRADIOSS ;
   les objets métier complexes utilisent des compositeurs spécialisés.
6. La génération du Starter et de l'Engine doit être déterministe et
   reproductible à CAO, maillage, bibliothèques et paramètres identiques.

## Lots proposés

### Lot A — identité des pièces

- Ajouter un UUID persistant par pièce dans le modèle.
- Construire un rapport de réconciliation à chaque relecture de CAO.
- Distinguer les correspondances certaines, les nouvelles pièces, les pièces
  disparues, les divisions/fusions et les ambiguïtés.
- Ne pas réaffecter un matériau, un contact ou une condition si la pièce n'a
  pas été retrouvée sans ambiguïté.
- Migrer les anciens modèles en attribuant une identité aux pièces courantes,
  avec un rapport indiquant que l'historique antérieur n'est pas récupérable.

### Lot B — modèle métier commun

- Introduire des références de pièces par UUID dans matériaux, conditions,
  contacts et liaisons.
- Garder une couche de résolution UUID -> tag Gmsh -> groupes INP/RADIOSS.
- Centraliser les règles de renommage/suppression des sélections.
- Valider les références avant toute génération de fichier.

### Lot C — moteur de cartes

- Exploiter les CFG pour les cartes simples.
- Réserver les compositeurs spécialisés aux cartes multi-entités ou aux
  objets métier.
- Décrire explicitement les dépendances entre cartes, groupes, surfaces,
  propriétés, matériaux et courbes.
- Ajouter des validations métier avant l'écriture du Starter.

### Lot D — Engine et fonctionnalités de calcul

- Modèle de données Engine indépendant des widgets.
- Paramètres de calcul, contrôles, sorties, courbes et pas de temps.
- Génération contrôlée du fichier Engine et tests de non-régression.

### Lot E — couverture du maillage

- INP2RAD et la vue de maillage reprennent les C3D15 de `main`. La génération native reste à étendre et à valider.
- Étendre l'ouvrier Gmsh aux types effectivement convertibles.
- Ajouter ensuite pyramides, prismes quadratiques et coques selon les
  capacités réelles de Gmsh et les cartes RADIOSS cibles.

## Lot A / début B — implémentation intégrée

Le format .shm 2 est désormais produit après lecture d'une CAO. Le registre
`identites_cao` contient les UUID, noms, signatures, tags de projection,
empreinte du STEP et version Gmsh. Les références dans les sélections de
volumes, matériaux, propriétés solides, conditions et rôles de contact sont des UUID sur disque.
À la lecture elles sont projetées vers les tags pour rester compatibles avec
les widgets et les exports natif et Abaqus.

- Une permutation de tags est appliquée simultanément à toutes les références.
- Une signature OCC combine masse, centre, boîte et inertie du solide et de
  ses faces, indépendamment de la triangulation. En absence de mesures OCC,
  repli sur la triangulation canonique, pas sur la seule boîte.
- Une correspondance exacte et unique conserve l'UUID. Pour un import du même
  contenu et par la même version Gmsh, une table de signatures identique
  permet aussi de maintenir les tags des pièces géométriquement identiques.
- Les pièces non reconnues sont préservées avec un tag négatif (orphelin).
  Il n'est jamais réutilisé comme tag Gmsh, même si le volume initial est
  recréé. Les définitions restent éditables et la génération Starter refuse
  les affectations manquantes ; l'export INP refuse une sélection de volumes
  partiellement orpheline. Décocher la pièce en défaut et cocher son remplaçant,
  ou remplacer la sélection nommée, est une réparation explicite.
- Migration v1 : un ancien tag n'est repris que si l'empreinte du STEP est
  renseignée et inchangée et le volume existe (le nom d'une pièce retenue
  doit aussi concorder). Historique des tags antérieurs non récupérable.
- Le cache géométrique dépend du contenu et de la version Gmsh installée.
  Une CAO modifiée depuis l'affichage interdit la sauvegarde et l'export ;
  la relecture invalide le maillage précédent. Le second import avant maillage
  contrôle aussi les volumes via les signatures OCC disponibles.

La signature OCC est un indice, pas une preuve d'identité topologique.
Elle peut manquer une modification aux mêmes caractéristiques métriques,
ou refuser une pièce pourtant équivalente. Pas de reconnaissance automatique
des fusions, divisions ou déformations ; les pièces non reconnues exigent
une réaffectation. Les sélections de faces et points, et les liaisons de
maillage par faces, sont traitées dans le milestone 2 ci-dessous.

Les tests du registre et de la projection sont indépendants de Qt/Gmsh.
`python -m unittest discover -s tests -p test_hub_modele_identites.py -v
python -m unittest discover -s tests -p test_hub_edition_cao.py -v`
exécute les scénarios d'intégration sans la suite pytest complète. À vérifier
sur un poste équipé : interface Qt, Gmsh réel et Starter OpenRADIOSS.

## Critères d'acceptation

- Une renumérotation des tags ne change pas l'identité persistante d'une pièce
  reconnue sans ambiguïté.
- Une ambiguïté est rapportée et bloque l'affectation automatique.
- Une pièce disparue ne laisse pas de définition orpheline silencieuse.
- Un ancien `.shm` reste ouvrable après migration explicite et sauvegarde.
- Une génération Starter/Engine est reproductible et ne modifie pas le modèle
  source sans action explicite.
- Chaque nouvelle fonction dispose de tests unitaires, dont des cas limites.

## Milestone 1 — fiabilisation du préprocesseur

- Repère orthonormé en bas à droite des vues 3D, commun aux vues de géométrie,
  de modèle et de résultats.
- Contrôles préalables communs à l'affichage du bilan et à l'export : maillage,
  affectations, matériaux et recettes, familles de surfaces compatibles avec
  les éléments quadratiques.
- Six modèles de référence reproductibles (VR2), données de matériau et de
  contact indépendantes des bibliothèques personnelles.
- Exécution et rapports Starter, Engine, TH et contrôles physiques (VR3–VR4),
  avec refus explicite d'une terminaison non confirmée (VR1).
- Diagnostic des sorties du solveur accessible dans le pipeline (VR5).

Voir [les cas de référence et le protocole de validation](../jeux_essai/reference/README.md).
**Acceptation encore ouverte** : lancer la campagne avec un vrai solveur et
son convertisseur TH, examiner les avertissements, vérifier les critères et
les tolérances, confirmer l'interface Qt6 sur le poste cible. Les tests de
composition et de protocole avec faux exécutables ne remplacent pas cette
étape.

## Milestone 2 — sélections CAO persistantes et réparables

Le format .shm 3 étend la réconciliation aux faces et aux sommets :
signature OCC de la face et de ses contours, position et faces incidentes du
sommet, UUID des pièces parentes. Le cache géométrique est régénéré. Le
second import avant maillage compare les signatures de faces disponibles
et leurs tags. Les anciennes versions 1 et 2 restent lisibles ; sauvegarder
une copie avant la migration, car un ancien SimulHub refusera le format 3.

- Les tags ne sont pas repris sur une CAO modifiée par simple proximité.
  Les correspondances signées, uniques et compatibles avec les pièces
  parentes sont réconciliées ; les faces ou sommets ambigus sont conservés
  comme références perdues. Sur une ancienne sélection non signée, la
  migration par repère n'est admise que si le contenu CAO est inchangé
  et le candidat unique.
- Dans l'arbre **Géométrie**, ouvrir la sélection marquée **À réparer**,
  choisir ses cibles dans la vue 3D, puis remplacer explicitement la
  sélection nommée. Son nom et les définitions qui la citent sont conservés.
- Dans l'arbre **Maillage**, les balayages et liaisons non reconnus restent
  visibles. Pour un balayage, choisir les nouvelles faces de départ et
  utiliser **Prendre les faces choisies** ; pour une liaison, choisir deux
  faces de pièces distinctes puis **Remplacer par les deux faces choisies**.
  Il est aussi possible de désactiver la règle. Un raffinement actif sur
  une sélection incomplète doit être réparé ou désactivé.
- Le maillage et les exports ne doivent pas exploiter de références perdues.
  Pour un sommet CAO correspondant à plusieurs nœuds du maillage, choisir
  explicitement le nœud dans la vue maillée.
- Les signatures sont métriques, et non des identifiants de topologie
  fournis par la CAO. Un volume modifié peut donc nécessiter une nouvelle
  affectation de ses faces, même si certaines sont inchangées. Sans mesures
  OCC, la signature de triangulation est conservatrice. Les sélections par
  identifiants de maillage restent liées à leur empreinte de maillage.

Tests ciblés :
```text
python -m unittest discover -s tests -p test_hub_identites_entites.py -v
python -m pytest tests/test_hub_fichier_modele.py tests/test_hub_geometrie.py tests/test_hub_maillage_cao.py
```
Vérification sur poste cible : enregistrer un assemblage à faces
coïncidentes avec une sélection de chaque pièce ; recharger le STEP
renuméroté, vérifier les surbrillances et générer un maillage. Modifier
ensuite une pièce et vérifier que les références non reconnues restent
éditables, ne changent pas de pièce et bloquent les exports concernés.
Réparer les sélections et vérifier les groupes des deux .rad. Ce scénario
sur STEP réel, Qt6 et solveur reste à valider.
