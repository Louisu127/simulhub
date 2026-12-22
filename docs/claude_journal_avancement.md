# SimulHub — Journal d'avancement

*Mis à jour automatiquement en fin de session. Relire avant de reprendre le travail.*

---

## 2026-12-22 — Préprocesseur, M6 : articulations, ressorts et contrôles

Suite et fin du lot M6 après la fusion de la PR 70. Louis accepte d'exclure pour l'instant les 13 cartes de contact non prises en charge, et annonce un besoin futur : les matières explosives, donc les contacts fluides.

Les articulations relient deux points de référence portés par des corps rigides. Le centre de gravité d'un /RBODY étant posé au point maître (ICOG = 3), un pivot placé ailleurs aurait faussé l'inertie : d'où les « points entraînés ». Le contrôle des jeux est une estimation sur le maillage, jamais bloquante. Rien n'a été lancé dans un Starter ni sous Windows. Détail : `collaboration/CONTACTS.md` et `docs/etat_versions.md` v3.50.

## 2026-12-22 — Préprocesseur, M6 : types de contact

Louis donne accès aux CFG réels (dépôt OpenCourant, contacts seulement) et fixe le parcours : l'utilisateur choisit un type de contact dans la bibliothèque, modélisé par une ou plusieurs interfaces.

La lecture des CFG réels a montré un défaut que les catalogues de test ne pouvaient pas montrer : les lignes facultatives des cartes étaient toujours écrites, ce qui décalait la raideur, le frottement et le jeu. Corrigé à la composition, sans changer le format des bibliothèques. Six types courants sont proposés, sans valeur physique imposée (sauf Idel = 1 pour la perforation avec érosion). Les choix d'options viennent du catalogue installé, en anglais.

Rien n'a été lancé dans un Starter. Suite : articulations et ressorts, cumuls cinématiques, jeux et pénétrations, mise à jour d'un contact quand sa paire de faces change. Détail : `collaboration/CONTACTS.md` et `docs/etat_versions.md` v3.49.

## 2026-12-22 — Préprocesseur, M6 : contacts et liaisons

Louis reprend le chantier du préprocesseur avec deux IA (Claude et Codex). M6
est confié à Claude : contacts sur des sélections nommées, contrôles avant
génération, liaisons. Récit et limites dans collaboration/JOURNAL.md et
collaboration/CONTACTS.md, versions dans etat_versions v3.48.

## 2026-12-19 — inp2rad : pentas du second ordre

Après la fusion de la PR #40, Louis demande aussi les C3D15. Radioss n'ayant
pas de penta à 15 nœuds, ils deviennent des /BRIC20 dégénérés (coins 3 = 4,
7 = 8, milieux des arêtes écrasées à 0), dans la même pièce et la même
propriété Isolid 16 que les hexas. La vue 3D les relit en pentas à 15 nœuds.
Pas encore lancé dans le starter. Détail dans etat_versions v3.39.

## 2026-12-19 — inp2rad : hexas du second ordre

Louis signale qu'inp2rad ne gère pas les hexas du second ordre. Reproduit sur
un bloc C3D20R : avertissement, aucun élément écrit, code 0 quand même. Louis
choisit de corriger le fichier d'Altair lui-même, en blocs balisés et testés
(fin du principe « inp2rad.py non modifié »). C3D20 / C3D20R deviennent des
/BRIC20 avec une propriété Isolid 16 ; la vue 3D lit les /BRIC20. Détail dans
etat_versions v3.38.

## 2026-12-18 — Lot 6c : contacts depuis la page Modèle

La page Modèle montre les contacts existants d'une pièce (lecture simple) et
compose une recette de contact de la bibliothèque de RadEdit pour les pièces
cochées, en ajout avant /END. Détail dans etat_versions v3.32.

## 2026-12-18 — Lot 6b : matériau de la bibliothèque depuis la page Modèle

Louis demande d'enchaîner les sous-lots en plusieurs PR, relues ensuite une à
une. `rad_config.py` passe dans `radcoeur/` (choix L6-a). La page Modèle
compose un matériau de la bibliothèque de RadEdit dans les unités du /BEGIN,
le met en attente avant /END et peut l'affecter à la pièce. Unités jamais
supposées : sans /BEGIN lisible, refus. Détail dans etat_versions v3.31.

## 2026-12-18 — Lot 6a : changer le matériau et la propriété d'une pièce

Chantier R fusionné (PR #31). Étude du lot 6 validée par Louis. Il propose
une copie de travail pour que la reconversion par inp2rad n'efface plus les
modifications ; retenu : l'original va dans `_inp2rad/`, le .rad garde son
nom et sa place (le starter exige que le nom suive /BEGIN). La page Modèle
change le matériau ou la propriété d'une pièce parmi les cartes du fichier
principal, avec aperçu, confirmation, sauvegarde et refus si le fichier a
changé ailleurs. Fin de la lecture seule pour le seul starter, actée dans
contexte_projet 6.4. Détail dans etat_versions v3.30.

## 2026-12-18 — Chantier R : cœur de RadEdit partagé, un seul Python

État des lieux montré à Louis avant tout déplacement
(chantier_r/etat_des_lieux_chantier_r.md des fichiers du projet) ; il valide
R-a à R-e et ajoute : un seul Python, celui de SimulHub, puisque RadEdit ne
peut plus vivre seul. Les sept modules sans Qt passent dans `radcoeur/`
(git mv, noms et invariants gardés). Piège couvert par un test : un module
importé sous deux noms (rad_cartes et radcoeur.rad_cartes) donnerait deux
ErreurRadEdit. pyside6-scintilla 5.6.9.0 (pour PySide6 6.12) a changé
getText() : corrigé dans rad_gui. PySide6 est désormais figé avec lui.
Aucun changement visible. Détail dans etat_versions v3.29 et RadEdit v1.13.

## 2026-12-17 (soir) — Refonte de l'interface, lot RF3 : Courbes dans l'établi

RF2 fusionné (PR #29). RF3 : l'assistant de courbes prend l'agencement de la
Vue 3D (arbre à gauche, réglages en sections repliables à droite) ; ses
tableaux restent entiers, sous le graphe, parce qu'ils sont trop larges pour
une colonne. Passerelle : « Page Courbes… » dans la Vue 3D enregistre le CSV
et l'ouvre dans un tracé (pas de transfert en mémoire : un modèle de courbes
ne référence que des fichiers). La refonte est finie ; prochain : chantier R.
Détail dans etat_versions v3.28.

## 2026-12-17 (soir) — Refonte de l'interface, lot RF2 : établi commun de l'analyse

RF1 fusionné (PR #28). RF2 : l'onglet des résultats est rebâti sur des briques
communes (bureau/hub_etabli) : arbre Pièces / Sondes / Courbes / Coupes à
gauche, réglages en sections repliables à droite. Sans champ, chaque pièce
a sa couleur (pastille dans l'arbre). La page Modèle n'est pas touchée (choix
de Louis : modélisation et analyse ne se présentent pas pareil). La page
Courbes rejoindra l'établi au lot RF3. Détail dans etat_versions v3.27.

## 2026-12-17 (soir) — Refonte de l'interface, lot RF1 : rail rangé et barre d'étude

Mise au clair du vocabulaire avec Louis : « chantier R » = cœur RadEdit
partagé (invisible) ; « refonte » = refonte graphique générale. Louis : on
finit la refonte d'abord, puis R, lot 6, lot 7. Étude et maquettes dans
refonte_interface/ (fichiers du projet). Réponses de Louis : RF1 + RF2
maintenant, RF3 (Courbes) après ; Journal sert peu, donc en bas près des
Réglages ; changer d'étude ferme ses onglets, y revenir les rouvre ; la vue
du modèle sert à modéliser, elle ne doit pas être présentée comme la vue des
résultats et les courbes (analyse).

RF1 livré : clé `page` sur les étapes du .ini (quels fichiers chaque page
propose, rien en dur), barre d'étude au-dessus des pages de travail, rail
rangé PRÉ / CALCUL / POST, onglets Modèle et Vue 3D rangés par étude en
mémoire seulement (rien d'écrit dans l'étude). Limite : un onglet rouvert
relit son fichier (réglages de vue perdus). Détail dans etat_versions v3.26.
Prochain : RF2 (établi commun pour Vue 3D et, à terme, Courbes ; Modèle garde
sa logique de modélisation).

## 2026-12-17 (soir) — Vue 3D, lot 5 : voir le modèle

Louis choisit les lots 5 à 7 (pré-traitement) avant le chantier R ; il
envisage à terme de se passer de PrePoMax (CAO et maillage : étude plus
tard). Objections faites : le lot 5 ne dépend pas du cœur RadEdit (qui ne lit
pas la géométrie) ; le lot 6 réutilisera matériaux et contacts de RadEdit,
d'où l'ordre proposé 5 → R → 6 → 7. Carte : Louis choisit que SimulHub
écrive dans le .rad aux lots 6–7, avec les garanties de rad_fichier.

Lot 5 livré : lecteur maison (.rad et .inp, pas de meshio). Louis a demandé
ensuite de séparer pré et post-traitement dans l'interface : page « Modèle »
à part dans le rail (sous Études), la page Vue 3D garde les résultats. inp2rad garde les numéros : la bille a les mêmes nœuds
et éléments en .rad et en .inp (test). Détail dans etat_versions v3.25.

---

## 2026-12-17 (soir) — Vue 3D : onglet réorganisé, panneau des courbes, échelle de couleur

Louis a essayé le lot 4 sous Windows sur un vrai calcul (bille) : fonctions
appréciées, mais les courbes s'entassaient dans un seul graphe (le bouton
« Effacer les courbes » était caché sous le graphe, Louis ne l'a pas vu) et
l'onglet devenait touffu. Maquette proposée puis validée (« pas mal ») ;
Louis a demandé en plus une échelle de couleur réglable pour ses captures.

Choix : on garde les noms des widgets, seule leur place change (tests
inchangés pour l'essentiel). Les réglages de couleur ne relisent rien.
Détail dans etat_versions v3.23.

---

## 2026-12-17 — Version 7.5 (en cours) : vue 3D de bureau, lot 4 (analyse)

### Le besoin

Reprise du chantier vue 3D après la traduction et l'étude exemple (demande
de Louis). Lot 4 de la feuille de route : déformée amplifiée, sonde, min /
max, composantes de tenseur. La performance attend toujours les durées
« Mesure » de Louis sur un vrai calcul.

### Ce qui a été vérifié avant d'écrire

- Les coordonnées des fichiers convertis sont déjà déformées : position −
  Displacement donne la géométrie initiale (jeu d'essai Impact.vtkhdf).
- Le convertisseur écrit les tenseurs des volumes en 6 composantes, ceux des
  coques en 3, sous des noms en « _3D » / « _2D ». La documentation Altair
  dit que les tenseurs de coques sont dans le repère de l'élément. L'ordre
  des cisaillements n'est écrit nulle part : supposé XY, YZ, XZ (VTK).
- Le deck moteur de l'étude exemple demande DISP, VEL, ACC, contacts,
  tenseurs de contraintes (volumes et coques), EPSP, VONM, etc.

### Livré

Voir etat_versions v3.17 : hub_vue3d 1.5 (P12–P16), hub_gui_vue3d 1.5
(U14–U16), 54 phrases anglaises, 36 tests de plus.

### Piège trouvé

Un observateur VTK ordinaire du relâchement du bouton gauche n'est jamais
appelé quand le style trackball a pris le « focus » à l'appui (GrabFocus).
Solution : observateurs passifs (PassiveObserverOn). Invisible dans les
tests sans rendu, trouvé sous Xvfb avec le vrai widget.

### À faire

- Louis : essayer sous Windows (sonde, déformée, composantes sur
  SIR-X_Recale1.vtkhdf), relever les durées « Mesure ».
- Vérifier l'ordre des cisaillements sur un cas connu (par exemple un
  élément en cisaillement pur XY), avant de se fier aux principales.

### Ajout le même jour : courbe d'une sonde

Louis veut tracer une courbe directement dans la vue 3D. La valeur de la
sonde sur tous les pas est lue avec h5py (une ligne par pas) plutôt qu'avec
VTK (le pas entier) : nouvelle dépendance proposée à Louis par une carte de
choix, recommandée et faite en attendant sa réponse. Graphe sous la vue,
plusieurs courbes, export CSV au format de l'assistant de courbes.

---

## 2026-12-16 — Version 7.5 (en cours) : vue 3D intégrée au bureau, lots 1 et 2

### Le besoin

Louis a aimé la vue 3D trame de la version serveur et veut la même chose dans
SimulHub bureau, avec à terme un pré et post-traitement maison : se passer le
plus possible de programmes externes (ParaView, puis l'interface de RadEdit,
gardés en secours). Usage local seulement. Animations de 10 à 500 Mo par pas,
100 à 400 pas.

### Décisions

- Option A de l'étude : VTK pur dans Qt. Écartées : pyvista (deuxième façon
  de faire à côté du code serveur), page trame dans QtWebEngine (serveur web
  local dans l'appli, deux technologies d'interface).
- Même cœur 3D pour bureau et serveur : nouveau paquet `vue3d/`, pas dans
  `coeur/` (le cœur reste sans VTK).
- Vue dans un onglet : 5e page du rail, un sous-onglet par fichier, trois
  zones (pièces, vue, réglages), agencement réutilisable pour le pré-traitement.
- Refonte générale de l'interface : étude avec maquettes avant le chantier
  « cœur RadEdit partagé », pas avant.
- Étude, feuille de route : `bureau_vue3d/` dans les fichiers du projet.

### Livré

- Lot 1 (PR #2, fusionnée) : `vue3d/hub_vue3d.py` 1.1 (P6, P7 : fenêtre de
  rendu fournie par l'interface). Deux tests de déploiement périmés réparés.
- Lot 2 : `hub_vue3d` 1.2 (P8 : seul le champ affiché est lu),
  `bureau/hub_gui_vue3d.py` 1.0 (U1–U9), `hub_gui` 6.3 (G28), `hub_core` 4.5
  (outil interne « vue3d »), `hub_config.ini` 4.6 (les .vtkhdf s'ouvrent dans
  SimulHub), `lancer_vue3d.py`, `Installer_dependances.bat` 1.2 (vtk).

### Lot 3 (même jour)

Louis ne pouvant pas encore essayer sous Windows, le lot 3 est fait sans ses
mesures. Vidéos présentables : rendu image par image, encodage par Qt
Multimedia (livré avec PySide6, aucune dépendance de plus), écriture par
`ecrire_fichier_neuf` (jamais d'écrasement). Échelle figée, temps affiché
décalé et mis à l'échelle, titre et barre d'échelle incrustés, lecture animée.
`hub_vue3d` 1.3 (P9–P11), `hub_gui_vue3d` 1.1 (U10–U13).

### À vérifier sur le poste réel

Codec obtenu sous Windows (H.264 espéré, MPEG-4 sinon) et lecture de la vidéo
dans PowerPoint. Installer vtk, ouvrir un gros .vtkhdf, relever les durées affichées dans
« Mesure » à l'ouverture et au changement de pas. Elles décident des
optimisations du lot 4 (peau calculée une fois, lecture en tâche de fond).

---

## 2026-09-10 — Version 6.2 : mode réduit (hub_moniteur v1.0, hub_gui v5.3)

### Le besoin

Un calcul OpenRADIOSS dure des heures. La demande était de pouvoir « mettre le
calcul en tâche de fond avec une fenêtre très réduite ». Après discussion, le
besoin réel s'est précisé : **fermer la fenêtre SimulHub pour qu'elle ne gêne
pas pendant un calcul long** — pas faire survivre un calcul à la fermeture de
l'application.

Cette distinction a fait toute la conception. Le détachement réel a été écarté
et documenté dans les décisions écartées du contexte : il aurait fallu
abandonner le tube de sortie (donc réécrire le mode `sortie = flux`, où la
sortie standard *est* le résultat), un processus superviseur pour
l'enchaînement et le marquage du statut, un verrou sur disque pour tenir G8
d'une session à l'autre, et un arrêt par PID.

### Ce qui a été fait

**`hub_moniteur.py` v1.0 — nouveau module.** Petite fenêtre de suivi, une ligne
par travail : étude, avancement, temps écoulé, dernière ligne de sortie, bouton
d'arrêt, plus un bouton « Revenir à SimulHub ».

C'est une **feuille** de l'architecture : aucun import depuis SimulHub, pas même
`hub_core`. Il reçoit des `EtatTravail` — un `dataclass` de texte et de nombres
— et émet deux signaux. Cela écarte l'import circulaire avec `hub_gui` et le
rend testable seul, en plateforme `offscreen`. Invariants M1 à M6.

Piège traité (M3) : la fenêtre n'a **pas de parent** et n'utilise pas le drapeau
`Qt.Tool`. Qt masque ces fenêtres en même temps que leur parent — le moniteur
aurait disparu exactement au moment où l'on masque la fenêtre principale.

**`hub_gui.py` v5.2 → v5.3.** Bouton « Réduire » (Ctrl+M) dans la barre d'outils
et dans le menu Fenêtre, avec la même `QAction` aux deux endroits (G16). Trois
invariants nouveaux :

- **G19** — le mode réduit fait `hide()`, jamais `close()`. Fermer déclencherait
  `closeEvent`, donc la question « quitter quand même ? », et un oui de trop
  tuerait un calcul de plusieurs heures.
- **G20** — toute question posée à l'utilisateur restaure d'abord la fenêtre
  (`_reveler`, appelé par `_erreur` et par la proposition d'enchaînement). En
  revanche une fin de calcul sans question ne restaure rien.
- **G21** — la zone de sortie d'un travail est plafonnée
  (`setMaximumBlockCount`).

Conséquence à ne pas oublier : `setQuitOnLastWindowClosed(False)` est
indispensable, sans quoi masquer la fenêtre principale ferait quitter Qt et
emporterait les calculs. La sortie devient donc explicite,
`QApplication.quit()` dans `closeEvent`.

**`hub_reglages.py` v1.5 → v1.6.** Deux préférences : `lignes_max_sortie` (5000
par défaut, 0 = illimité, bornée entre 200 et 500000 à la lecture) et
`moniteur_au_dessus` (vrai par défaut). Au passage, la clé `panneaux_masques`
était déclarée **deux fois** dans `DEFAUTS` — sans conséquence, les deux valeurs
étant identiques, mais l'un des deux commentaires citait des identifiants de
panneaux inexacts. Doublon supprimé, un test le verrouille.

### Le vrai gain, et ce qu'il n'est pas

Masquer la fenêtre **ne libère aucune ressource** : une fenêtre Qt inactive ne
consomme pas de CPU, et le solveur sature le disque bien avant que SimulHub ne
pèse. Le seul poste qui grandissait vraiment était la zone de sortie sans
plafond, où un moteur de plusieurs heures accumulait tout son listing. C'est
G21 qui apporte le gain mesurable, pas le mode réduit lui-même.

### Tests

**212 tests** (186 avant). Nouveaux : `test_hub_moniteur.py` v1.0 (19 tests) et
6 tests de préférences dans `test_hub_reglages.py` v1.3, plus le test du
doublon.

`test_hub_moniteur.py` est le premier fichier de tests du projet qui construit
des widgets. Deux précautions à reprendre : `QT_QPA_PLATFORM=offscreen` posé
**avant** l'import de PySide6, et une seule `QApplication` par session pytest.
Le fichier se saute entièrement si PySide6 n'est pas installé.

### À vérifier sur le poste réel

- Le comportement « toujours au-dessus » sous Windows par-dessus PrePoMax et
  ParaView. Sur certaines configurations, `WindowStaysOnTopHint` demande un
  `show()` après changement de drapeau ; ici le drapeau est posé à la
  construction, ce qui devrait éviter le problème — à confirmer.
- Le débit de lignes du moteur OpenRADIOSS. Le moniteur pousse une mise à jour
  à chaque ligne reçue ; si le listing est très bavard, il faudra regrouper les
  mises à jour sur un minuteur.
- La valeur utile de `lignes_max_sortie` sur un vrai calcul long.

### Prochaines étapes possibles

- Découper `hub_gui.py` (2800 lignes) : la boîte de réglages est le prochain
  candidat évident, le moniteur ayant montré que la découpe est faisable.
- Reprendre les questions ouvertes du contexte, toujours en attente du premier
  essai réel (chemins OpenRADIOSS, `AnimToVTKHDF.bat` sans shell,
  `EROSION_STAT`).

---

## 2026-09-05 — Rattrapage de journal : hub_outils v3.2 + hub_gui v5.1 (version 6 complète)

### Contexte de cette entrée

La tâche planifiée a constaté un écart entre le journal (qui disait que hub_outils n'était pas encore adapté) et les fichiers réels du projet (hub_outils v3.2 et hub_gui v5.1 entièrement fonctionnels). Une ou plusieurs sessions ont eu lieu sans que le journal soit mis à jour. Cette entrée documente l'état réel tel qu'il ressort des fichiers.

---

### Ce qui a été accompli (non journalisé jusqu'ici)

**`hub_outils.py` v3.2 — adaptation complète aux modes d'entrée/sortie v4.0.**

C'est le travail que le journal du 4 septembre listait comme « prochaine étape ». Il est fait. Points clés :

- **`variables_pour_unite()`** : nouvelle fonction qui construit le dictionnaire de substitution à partir d'une `Unite` (I15, O7). En mode `groupe`, elle expose `{fichiers}`, `{nombre_fichiers}`, `{sortie}`, `{dossier_sortie}`, `{nom_sortie}`. La variable `{base}` est celle de la **série** et non du premier fichier, pour que le `.vtkhdf` d'un calcul « chute_1m » ne s'appelle pas « chute_1mA001.vtkhdf ».
- **`lancer_et_suivre()` avec `fichier_sortie`** : paramètre optionnel pour le mode `flux` — la sortie standard est écrite en binaire dans ce fichier plutôt que décodée ligne par ligne. Contourne le problème de l'UTF-16 que PowerShell injecte lors d'une redirection et que ParaView refuse.
- **`Execution`** : classe-poignée permettant à l'interface d'arrêter un processus sans jamais manipuler d'objet subprocess (O6).
- **Invariant O7** : ce module ne décide jamais du découpage des entrées ni du nom d'un fichier de sortie. Il reçoit une `Unite` déjà constituée par le cœur et, le cas échéant, une destination déjà calculée par l'appelant.

**`hub_gui.py` v5.1 — interface complète, concurrence entre études, archivage/export/restauration.**

Un très grand travail, allant de v3.0 (qui ne savait que déclarer des statuts) à v5.1 (qui lance, suit, archive et exporte). Nouveaux invariants G7 à G17 documentés dans l'en-tête. Principales fonctionnalités ajoutées :

- **Lancement suivi des phases** (`lancer_phase`, `_preparer_unites`, `_demarrer_lot`) : le bouton ▶ d'une phase construit les `Travail`, lance des `TacheOutil` dans des fils séparés (G9), suit la progression et rend compte du code de retour — avec traduction via `codes_retour` (I15).
- **Concurrence entre études** (G8, v5.0) : plusieurs études peuvent travailler en parallèle, dans la limite de `etudes_simultanees`. Un seul travail par étude, jamais deux. Chaque travail a son onglet de sortie, son bouton Arrêter. `TravailEnCours` regroupe l'état de chaque traitement.
- **Enchaînement automatique** (G11) : après la fin d'un moteur, les conversions peuvent se lancer d'office ou avec confirmation, selon la préférence `conversion_automatique`. L'enchaînement est annulé sur tout échec ou interruption.
- **Confirmation d'écrasement transmise à l'outil** (G13) : `option_ecrasement` est passé en argument au processus, pour les outils qui protègent leurs sorties eux-mêmes.
- **Opérations fichiers en fil séparé** (G17, `TacheFichiers`) : export, archivage, restauration — tout ce qui peut prendre des minutes — tourne hors du fil principal. La fenêtre reste utilisable pendant ce temps.
- **Archivage-purge** (G14) : seule action irréversible. Candidats = fichiers bruts dont la sortie convertie existe sur le disque. Confirmation, lecture de l'archive avant toute suppression (A7). Bouton « Non » par défaut.
- **Export en .zip** : option d'exclure les bruts déjà convertis pour alléger. `ecraser=True` transmis à hub_actions (QFileDialog a déjà demandé).
- **Restauration d'archive** (G15) : remet les fichiers en place sans écraser ce qui existe. Non annulable (une extraction à moitié faite bloquerait A2).
- **Signalement des archives** (G15) : si une étude a des archives, un bandeau l'indique dans son en-tête, avec le bouton « Restaurer… ».
- **Menu Fenêtre** (G16) : Projet, Pipeline, Calcul, Journal — chaque panneau contrôlé par une seule QAction partagée entre le menu et la barre d'outils.
- **Titres de phase repliables** + `replier_phases_vides` : préférence qui masque d'office les phases sans fichier.
- **Onglet Préférences** dans les réglages : `choix_outils` construit depuis le `.ini` seul (G1), une liste déroulante par phase qui propose plusieurs outils.

**172 tests au total** (core 65, actions 44, outils 26, reglages 23, etat 14).

---

### État réel en ce jour (2026-09-05)

**La version 6 de SimulHub est complète.** Tous les modules fonctionnent ensemble :

- Le cœur (`hub_core.py` v4.0) classe, scanne, constitue les unités.
- Les outils (`hub_outils.py` v3.2) lancent, suivent, redirigent.
- L'interface (`hub_gui.py` v5.1) orchestre lancements, concurrence, archivage, export, restauration.
- 172 tests couvrent les cas normaux et les cas limites de toutes les couches.

**Ce qui reste à faire avant le premier essai réel :**

- Corriger les chemins OpenRADIOSS fictifs dans le `.ini` (chemins réels après installation).
- Vérifier que `AnimToVTKHDF.bat` se lance correctement sans passer par le shell (invariant O1). Une ligne de repli `cmd.exe /c "..."` est commentée dans le `.ini` au cas où.
- Confirmer que le champ VTKHDF s'appelle bien `EROSION_STAT` après conversion Kitware (pour le seuillage ParaView).
- Vérifier le comportement de `th_to_csv` : écrit-il dans le dossier courant ou à côté de son entrée ? Si à côté, retirer `sous_dossier_sortie`.

**Questions encore ouvertes** (inchangées depuis le 4 septembre) :

- Le convertisseur VTKHDF a-t-il besoin d'un environnement ? (Déclaré sans `environnement = openradioss`.)
- Variables d'environnement OpenRADIOSS réelles et leur valeur exacte (`OMP_NUM_THREADS`, `RAD_CFG_PATH`, `RAD_H3D_PATH`).
- Formats d'import PrePoMax à confirmer (OBJ, `.unv`, `.vol`, `.msh` sont présents dans le `.ini` mais non confirmés).

**Limites connues non résolues :**

- Scan synchrone : la fenêtre se fige pendant le parcours. Le passage en QThread est prévu mais non fait.
- Compteur de progression inutile en mode groupe : le VTKHDF fait une seule exécution longue, la barre reste à 0/1.
- `hub_gui.py` dépasse 2600 lignes. Risqué pour les modifications en masse. À découper (boîte de réglages + classes de tâches pourraient partir dans leurs propres modules).

---

## 2026-09-04 — Version 4.0 : comportement des outils déplacé de la phase vers l'outil

### Ce qui a été livré

Cette session a produit une refonte structurante de la façon dont les outils décrivent leur comportement, motivée par l'arrivée d'un deuxième convertisseur d'animations (Kitware VTKHDF), interchangeable avec l'historique `anim_to_vtk`.

**`hub_core.py` v4.0 — trois clés déménagent de `[phase:...]` vers `[outil:...]`.**

Jusqu'en v3, `redirection`, `sous_dossier_sortie` et `parallelisable` étaient portées par la phase. Ce découpage était cohérent tant qu'une phase n'avait qu'un seul outil possible. Dès qu'on en propose deux interchangeables, la moitié des réglages devenait fausse selon l'outil choisi.

Le déménagement est **bloquant** : un `.ini` de version 3 est refusé au chargement avec un message qui dit quoi déplacer et où. Pas de compatibilité arrière, délibérément.

Deux nouveautés accompagnent ce déménagement :

- **Modes d'entrée** (`entree = fichier | groupe`) : en mode `groupe`, toute une série temporelle est regroupée en une seule exécution. C'est ce qu'attend le convertisseur VTKHDF, qui produit un fichier unique pour une série de 300 animations. En mode `fichier` (défaut), une exécution par fichier d'entrée.

- **Modes de sortie** (`sortie = fichier | flux | argument`) : `flux` signifie que l'outil écrit sur stdout et que SimulHub redirige vers un fichier qu'il nomme lui-même. `argument` signifie que SimulHub calcule le chemin et le passe à l'outil. Dans les deux cas, `extension_sortie` est obligatoire. Pour `fichier` (défaut), l'outil nomme son fichier lui-même et SimulHub ne sait pas d'avance ce qui sortira.

- **`codes_retour`** : table `code → phrase` déclarée sur l'outil. Les enveloppes du projet publient leurs codes (2 = dossier introuvable, 20 = convertisseur absent…) ; sans cette table, l'interface ne pourrait afficher qu'un numéro nu.

- **`constituer_unites()`** : nouvelle fonction qui découpe les entrées d'une phase en exécutions. En mode `fichier`, une unité par fichier. En mode `groupe`, une unité par série (clé = dossier + nom de base). Le tri est **numérique**, pas lexicographique : `A1000` vient après `A002`, jamais avant. C'est l'invariant I16 — un tri lexicographique donnerait une animation valide, lisible, et fausse, sans aucune alerte.

Nouveaux invariants : **I15** (modes d'entrée/sortie portés par l'outil, jamais la phase) et **I16** (tri numérique des séries temporelles).

**`hub_config.ini` v4.0 — deux outils interchangeables pour la conversion des animations.**

- `[outil:anim_to_vtkhdf]` : convertisseur Kitware, outil par défaut. Mode `entree = groupe`, `sortie = argument`, `extension_sortie = .vtkhdf`. Produit un fichier unique pour toute la série, bien plus rapide à lire dans ParaView. Table `codes_retour` complète (codes 1 à 30). Sous-dossier `resultats/vtkhdf`.
- `[outil:anim_to_vtk]` : outil historique OpenRADIOSS, conservé en repli. Mode `entree = fichier`, `sortie = flux`, `extension_sortie = .vtk`. Sous-dossier `resultats/vtk`. Parallelisable.
- `[phase:conversion_animations]` : déclare `outils = anim_to_vtkhdf, anim_to_vtk`. L'utilisateur choisira dans les réglages.

**`test_hub_core.py` v4.0 — nouveaux tests.**

- Refus d'un `.ini` v3 (clés sur la phase).
- Modes d'entrée/sortie : lecture, valeurs par défaut, refus des combinaisons incohérentes (sortie nommée sans extension, extension inutile avec `sortie = fichier`, `sortie = argument` sans variable dans la commande, mode inconnu).
- `codes_retour` : lecture, code 0 refusé.
- Outils interchangeables : `outils` lus, outil par défaut, préférence, préférence périmée, outil inconnu refusé.
- `constituer_unites` : mode `fichier`, mode `groupe`, tri numérique (cas central), deux séries ne se fondent pas, même nom de base dans deux dossiers reste séparé, fichier sans index, index non numérique, entrées vides, mode inconnu.

### État en fin de session (tel que journalisé à l'époque)

*Note : le journal de cette session était incomplet. La session suivante a adapté hub_outils et hub_gui — voir l'entrée du 2026-09-05 ci-dessus pour l'état réel.*

La version 4.0 du cœur et de la configuration est complète. Les tests couvrent les cas normaux et les cas limites des nouveautés.

---

## 2026-09-01 — Réécriture de hub_gui.py + passage à 67 tests (version 3 complète)

### Ce qui a été livré

Cette session a complété la version 3 du projet en réécrivant l'interface, qui était la seule pièce restée cassée à la fin de la session du 31 août.

**`hub_gui.py` v3.0 — réécriture complète.**
L'ancienne interface attendait une liste plate d'études (`scanner()` v1). La nouvelle suit l'API v3 : elle affiche un arbre projet → étude à gauche, et une vue processus par branche et par phase à droite. Points clés :

- Invariants G1 à G6 documentés dans l'en-tête.
- Arbre filtrable en temps réel (filtre par nom de projet ou d'étude, G4 : sélection restaurée par chemin après rescan).
- Vue processus construite à partir des branches et phases du `.ini` ; chaque phase affiche le statut déclaré (hub_etat) et les fichiers observés (hub_core) côte à côte, sans les confondre (G5).
- Enregistrement automatique du statut à chaque changement de combobox, sans bouton « Enregistrer » (G2 + hub_etat).
- Repli paresseux des séries de fichiers : la liste n'est construite qu'au premier dépliage, pour ne pas ralentir l'affichage d'une étude de 480 animations (G6).
- Bouton ⟳ par phase pour proposer de marquer l'aval « à refaire » en cascade, avec confirmation avant d'écrire.
- Journal du scan affichable/repliable dans la barre d'outils.
- Toutes les erreurs `ErreurSimulHub` attrapées et présentées en boîte de dialogue (G3).

**`hub_core.py` v3.1** — corrections mineures suite à l'intégration avec l'interface. Aucun changement de comportement observable.

**`hub_config.ini` v3.1** — ajustements de libellés et de l'ordre de quelques étapes, suite aux premiers tests réels de l'interface.

**Tests : 67 au total** (42 en fin de session du 31 août). Les nouveaux tests couvrent principalement les cas limites de `hub_etat.py` et les chemins d'erreur de `hub_actions.py`.

### État en fin de session

L'ensemble de la version 3 est fonctionnel : cœur, état, actions, outils, interface, tests. SimulHub se lance, scanne une arborescence réelle, affiche les projets et les études, et permet de déclarer l'avancement phase par phase.

---

## 2026-08-31 — Session de refonte majeure (version 2 du projet)

### Ce qui a été livré

**Contexte général.** La session a produit une refonte complète du cœur et de la configuration, passant de 15 tests à 42 tests qui passent. L'interface (`hub_gui.py`) est délibérément laissée en attente : elle doit être réécrite de zéro pour suivre la nouvelle API.

**Décision structurante : abandon des ancres au profit du modèle positionnel.**
La version 1 devinait si un dossier était une étude en cherchant un fichier ancre (`.pmx`, `.inp`, `_0000.rad`). Ce mécanisme a été supprimé. La raison : une ancre manquante fait disparaître une étude entière sans aucun message d'erreur. Désormais, le niveau dans l'arborescence décide : niveau 1 = projet, niveau 2 = étude. Sans exception.

**Modules produits ou mis à jour :**

- `hub_core.py` v3.0 — réécriture complète sur le modèle positionnel. Invariants I1 à I13. Ajoute le concept de `Projet` (absent en v1 qui renvoyait une liste plate d'études). L'invariant I13 est nouveau : le cœur ne connaît que les faits observés sur le disque, jamais l'avancement déclaré.

- `hub_etat.py` v1.0 — module entièrement nouveau. Conserve l'avancement déclaré de chaque étude (à faire / en cours / fait / à refaire) dans un fichier JSON par étude, sous `<etude>/_simulhub/etat.json`. Résout un problème fondamental : les fichiers CalculiX n'ont aucune trace exploitable sur le disque (les résultats restent dans le `.pmx`). Pour cette branche, l'état déclaré est la seule information disponible. Invariants E1 à E6. Séparation stricte : le cœur observe le disque, hub_etat conserve ce que l'utilisateur déclare, l'interface confronte les deux.

- `hub_actions.py` — module de création (projets, études, import de fichier). Seul module autorisé à écrire dans les dossiers d'études. Invariant A2 : aucun écrasement, jamais. Fichiers copiés, jamais liés, pour que l'étude reste autonome.

- `hub_outils.py` v2.1 — lancement des applications externes. Inchangé dans son principe, mis à jour pour suivre la nouvelle API du cœur.

- `hub_config.ini` — configuration réécrite. Ajout des étapes de géométrie, remplacement de `ancre` par `depart` (informatif seulement), ajout de `prefixe_ignore` et du squelette d'étude, ajout de la section `[etat]`.

- `test_hub_core.py`, `test_hub_actions.py`, `test_hub_etat.py` — 42 tests au total. Chaque fichier de test construit sa propre arborescence temporaire ; pas de dépendance à l'ordre ni au disque de la machine.

### Ce qui reste cassé

`hub_gui.py` ne fonctionne plus. Il attend l'ancienne API (`scanner()` qui retournait une liste plate d'études, sans notion de `Projet`). Il doit être réécrit.

---

*Les entrées suivantes seront ajoutées automatiquement par la tâche planifiée.*
