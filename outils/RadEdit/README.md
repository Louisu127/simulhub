<!-- Version de ce fichier : 0.25.4 (2027-01-01 : LAW97 explosif) ; 0.25.3 (2026-12-22 : manifeste standard) ; 0.25.2 (2026-12-19 : éditeurs des bibliothèques partagés avec la page Modèle de SimulHub) ; 0.25.1 (2026-12-18 : rad_config.py déplacé dans radcoeur, lot 6b de SimulHub) ; 0.25 (2026-12-18 : chantier R, cœur partagé et Python de SimulHub) ; 0.24 (2026-12-16) ; 0.22 (2026-11-16) -->
# RadEdit 0.25 (Legacy)

Éditeur spécialisé pour les fichiers `.rad` d'OpenRADIOSS.

Appelé par SimulHub comme n'importe quel outil externe, ou lancé seul par
`Lancer_RadEdit.bat`. **Depuis la 0.25, il ne marche plus hors de SimulHub**
(voir « Chantier R » ci-dessous).

Ouvre, colore, analyse, navigue, **replie**, **édite**, **enregistre**,
**insère des cartes paramétrées** et **insère des matériaux** depuis une
bibliothèque, convertis dans les unités du deck. Depuis la 0.17, il tient une
**bibliothèque de contacts** (recettes de cartes /INTER et /SURF) ; depuis la
0.18, ces recettes s'**importent** et s'**exportent** (voir
`rad_contacts_format.md`) ; depuis la 0.19, elles s'**insèrent** dans le deck
ouvert (`Ctrl+Shift+K`). La 0.21 ajoute à la bibliothèque de matériaux
**LAW70** (mousse tabulée), **LAW62** (visco-hyperélastique) et les
viscosités additionnelles **/VISC/PRONY** et **/VISC/LPRONY**. La 0.22 permet
d'**importer** et d'**exporter** des matériaux, comme les recettes de contact
(voir `rad_materiaux_format.md`). Le schéma 0.9 (2027-01-01) ajoute **LAW97**
(JWLB), explosif réactif, avec le type de matériau **Explosif**.

**Chantier R (0.25, 2026-12-18).** Le cœur sans Qt de RadEdit (`rad_cartes`,
`rad_deck`, `rad_fichier`, `rad_unites`, `rad_insertion`, `rad_materiaux`,
`rad_contacts`, et `rad_materiaux_lois.toml`) est sorti dans le paquet commun
`SimulHub\radcoeur\`, importé par RadEdit et par SimulHub (pré-traitement des
lots 6 et 7). RadEdit est « Legacy » : il reste lançable et ses tests restent
verts, mais on n'y ajoute plus de fonctions. Il tourne sur **le Python de
SimulHub** (choix de Louis) ; son ancien dossier `python\` n'est plus utilisé
et peut être supprimé. Les bibliothèques `rad_materiaux.json` et
`rad_contacts.json` restent dans ce dossier : SimulHub lit les mêmes.

**Éditeurs des bibliothèques partagés (2026-12-19).** Les éditeurs de la
bibliothèque de matériaux et de la bibliothèque de contacts (menu Carte) sont
désormais ceux de SimulHub (`SimulHub\bureau\hub_bib_materiaux.py` et
`hub_bib_contacts.py`), ouverts aussi depuis la page Modèle. Ils sont écrits en
français et suivent la langue choisie dans SimulHub ; le reste de RadEdit
reste en anglais. Ouvrir une bibliothèque la relit sur le disque, et
l'enregistrement est refusé si l'autre programme l'a modifiée entre-temps :
rien n'est écrasé.

**Interface en anglais (0.24).** RadEdit passe « Legacy » : son cœur sera
partagé avec SimulHub. En attendant, ses menus, boutons et messages sont
écrits directement en anglais, sans catalogue de traduction. Ce README cite
encore les anciens libellés français. Les messages qui viennent des modules
de cœur (analyse, matériaux, contacts) et les libellés de
`rad_materiaux_lois.toml` restent en français pour l'instant.

---

## 1. Installation

Emplacement prévu : `SimulHub\outils\RadEdit\`

RadEdit tourne sur **le Python de SimulHub** (0.25). PySide6, pyside6-scintilla
et pytest sont dans `requirements.txt`, à la racine de SimulHub, et
s'installent avec le reste (setup.exe, ou `Installer_dependances.bat` de
SimulHub ; celui de ce dossier ne fait plus que l'appeler).

> **Versions figées.** pyside6-scintilla est compilé pour UNE version mineure
> de PySide6 : la 5.6.9.0 exige PySide6 6.12. `requirements.txt` fige
> donc `PySide6>=6.12,<6.13` et `pyside6-scintilla==5.6.9.0`. Pour monter de
> version, changer les deux **ensemble**, puis relancer `Lancer_tests.bat`.

Les deux `.bat` (`Lancer_RadEdit.bat`, `Lancer_tests.bat`) trouvent
l'interpréteur via `_trouver_python.bat`, qui appelle celui de SimulHub
(`python\`, puis `WPy64-*\python\`) et vérifie que pyside6-scintilla est
installé : sans lui, `pythonw.exe` échouerait sans aucun message. Le paquet
`radcoeur` est trouvé par la ligne `..` du `._pth` de SimulHub, ou, avec un
Python ordinaire, par `rad_racine.py` (importé en premier par `rad_gui`,
`rad_web`, `rad_rapport` et `conftest.py`).

**Un seul réglage est indispensable avant le premier lancement** : la clé
`cfg_radioss` de `rad_config.ini`, qui doit désigner le dossier `config\CFG`
de l'installation OpenRADIOSS. C'est là que RadEdit lit tout ce qu'il sait du
langage. Sans elle, il refuse de démarrer avec un message explicite.

```
Lancer_RadEdit.bat                    ouvre la fenêtre
Lancer_RadEdit.bat mon_calcul_0000.rad ouvre directement ce fichier
```

Aucun chemin absolu n'apparaît dans les fichiers livrés. Les `.bat` déduisent
les dossiers de leur propre emplacement.

---

## 2. D'où vient ce que RadEdit sait

De nulle part ailleurs que des fichiers `.cfg` d'OpenRADIOSS. Aucun mot-clé,
aucune largeur de colonne n'est écrite en dur dans le code.

Ces fichiers sont **lus en place**, jamais copiés : RadEdit suit donc
automatiquement les mises à jour d'OpenRADIOSS, et la licence Siemens qui les
couvre n'est pas mise en cause.

Deux mécanismes, tous deux essentiels et tous deux invisibles si on ne les
connaît pas :

**Les dossiers de version sont des incréments, pas des copies.** `radioss2026`
ne contient que ce qui a changé cette année-là (61 fichiers) ; la description de
`/NODE`, inchangée depuis toujours, ne vit que dans `radioss41` (34 fichiers).
Chaque version possède en revanche un index complet, `data_hierarchy.cfg`.
RadEdit lit l'index de la version cible, puis remonte les dossiers du plus
récent au plus ancien pour retrouver chaque fichier.

> **L'ordre des versions ne doit jamais être calculé.** Un tri numérique ou
> alphabétique classerait `radioss2612` avant `radioss2017` et fausserait toute
> la chaîne, sans le moindre message d'erreur. Cet ordre est une liste explicite
> dans `[versions]` de `rad_config.ini`.

**Le fichier moteur n'est pas décrit.** Les `.cfg` couvrent le starter
uniquement. Les cartes de `_0001.rad` (`/RUN`, `/PRINT`, `/ANIM`, `/MON`) sont
déclarées à la main dans `[cartes_moteur]` du `.ini` : reconnues et colorées,
mais sans mise en page. Ajouter une ligne au `.ini` suffit à en déclarer une
nouvelle, sans toucher au code.

---

## 3. Ce que fait la version 0.2

- **Coloration.** Un mot-clé absent du catalogue apparaît en rouge. C'est
  probablement le retour le plus utile de l'outil : une faute de frappe dans un
  nom de carte se voit immédiatement, au lieu d'attendre le lancement du
  starter.
- **Règle de colonnes.** Au-dessus de l'éditeur, les limites des champs de la
  ligne courante et leur nom. Le champ sous le curseur est surligné, et la barre
  d'état donne son nom, son type et ses colonnes. Le tracé s'arrête à
  `colonnes_max` (100 par défaut), marquée d'un trait.
- **Grille de colonnes.** Un trait vertical léger toutes les `grille_colonnes`
  colonnes (10 par défaut) dans le fond du texte, plus un trait marqué à
  `colonnes_max`. Les champs RADIOSS faisant 10 ou 20 caractères, chacun tombe
  exactement sur un ou deux intervalles : on situe une valeur sans compter.
- **Affichage fidèle.** Ce que montre l'éditeur correspond au fichier,
  caractère par caractère. Les options `afficher_fins_de_ligne` et
  `afficher_espaces` rendent visibles les caractères invisibles — utile quand le
  starter refuse un deck sans raison apparente.
- **Cartes favorites.** `Ctrl+I` : une carte enregistrée avec toutes ses
  valeurs se rappelle en un clic. En pratique une bibliothèque personnelle de
  matériaux et de propriétés. Un favori dont la mise en page a changé depuis son
  enregistrement charge le mot-clé mais **pas** les valeurs, en disant pourquoi.
- **Bibliothèque de contacts (0.17, première livraison).** Menu Carte →
  « Bibliothèque de contacts… ». Une RECETTE décrit un groupe de cartes que
  l'on réinsère souvent — par exemple trois `/INTER/TYPE19` (projectile-cible,
  auto-contact projectile, auto-contact cible) et leurs surfaces. Elle déclare
  des rôles (« projectile », « cible »), des paramètres avec unité et valeur
  par défaut, une surface ou un groupe de nœuds par couple (rôle, mot-clé), et
  pour chaque champ de chaque interface sa source : vide, valeur fixe
  (entiers seulement), paramètre, identifiant d'un groupe ou titre. L'onglet
  Aperçu compose la recette avec des pièces et des identifiants FICTIFS.
  Les identifiants partent des bases de `rad_config.ini` ([contacts]) :
  premier libre strictement au-dessus.
- **Insérer un contact (0.19).** Menu Carte → « Insérer un contact… »
  (`Ctrl+Shift+K`). Choix de la recette (une recette incomplète est grisée,
  la raison en bulle d'aide), des pièces de chaque rôle parmi les `/PART` du
  deck, des valeurs des paramètres (préremplies, converties dans les unités
  du `/BEGIN`) et des identifiants (proposés libres, modifiables). Tout ce qui
  empêche l'insertion est affiché d'un coup au-dessus de l'aperçu : rôle sans
  pièce, **même pièce dans deux rôles** (refusé), identifiant déjà pris dans
  le deck ou en double, valeur illisible, unités manquantes. Le bloc est posé
  à la ligne du curseur, et `Ctrl+Z` le retire entier. Les valeurs saisies ne
  modifient jamais la recette. Deux choix délibérés : l'insertion crée
  toujours ses propres surfaces (elle ne réutilise pas celles du deck), et
  elle suppose la recette bien conçue (elle ne cherche pas de ligne manquante).
  Le recensement du deck prend 0,06 s sur un fichier de 110 Mo (2,6 s en 0.18).
- **Import et export de recettes (0.18).** Boutons « Importer… » et
  « Exporter… » sous la liste des recettes. Le fichier d'échange a le format
  exact de `rad_contacts.json`, décrit dans **`rad_contacts_format.md`** : une
  recette peut donc être écrite à la main, ou par une autre application à
  partir d'un deck, puis importée. L'export écrit les recettes cochées (saisie
  non enregistrée comprise) et refuse d'écrire sur `rad_contacts.json`. À
  l'import, un nom déjà pris devient « nom (importé) » ; remplacer une recette
  existante doit être choisi explicitement, ligne par ligne. L'import va dans
  la liste de l'éditeur : il faut **Enregistrer** pour le garder. Le fichier
  importé n'est jamais modifié.
- **Préférences.** Menu Affichage. Écrit dans `rad_config.ini` sans en détruire
  les commentaires ; effectif au redémarrage.
- **Analyse en continu.** L'analyse tourne dans un fil séparé ; la frappe reste
  fluide pendant qu'elle travaille et le résultat s'installe dès qu'il est prêt.
  Il n'y a plus de taille au-delà de laquelle RadEdit cesse d'analyser.
- **Contrôle de longueur.** Une ligne dépassant `colonnes_max` est surlignée en
  rose au-delà de la limite. Mesuré sur les decks de test d'OpenRADIOSS : un
  seul gabarit sur 4010 dépasse 100 colonnes, et 3 lignes sur 111 046. Une ligne
  plus longue est presque toujours une erreur, et le starter la lit tronquée
  sans rien dire.
- **Plan du fichier.** Arbre famille → cartes, filtrable, avec le nombre de
  lignes de chaque carte.
- **Repli.** Un triangle dans la marge replie une carte ; les blocs de plus de
  `repli_auto` lignes (12 par défaut) sont repliés dès l'ouverture. Un `/NODE`
  de cinquante mille lignes tient alors sur une ligne et la structure du calcul
  apparaît d'un coup d'œil. `Ctrl+M` bascule la carte courante, double-clic dans
  le plan aussi.
- **Édition et enregistrement.** `Ctrl+S`. L'écriture est atomique et l'état
  antérieur conservé dans `<nom>.rad.sauvegarde`.
- **Insertion de cartes paramétrées.** `Ctrl+I` : choix du mot-clé, un champ de
  saisie par colonne étiqueté du nom lu dans le `.cfg`, aperçu du texte exact
  aux colonnes définitives, et les lignes d'en-tête écrites comme le fait
  HyperCrash. **La carte est posée à la ligne du curseur** (0.14) : curseur en
  colonne 0, elle passe avant la ligne courante ; ailleurs dans la ligne, juste
  après elle. Une ligne existante n'est jamais coupée en deux, ce qui
  décalerait les colonnes des deux morceaux.
- **Bibliothèque de matériaux (0.10).** Voir la section suivante.

### Bibliothèque de matériaux

Menu **Carte** :

- **Bibliothèque de matériaux…** : créer, dupliquer, modifier, supprimer des
  matériaux. Un onglet par groupe de paramètres ; chaque champ porte un nom
  clair, son unité, et sa description en bulle d'aide. Les courbes se saisissent
  dans un tableau de points, les séries de termes (0.21) dans un tableau d'une
  ligne par terme. Rien n'est écrit avant **Enregistrer**.
- **Insérer un matériau…** (`Ctrl+Shift+I`) : choix du matériau, de la loi
  (les lois incomplètes sont grisées, avec ce qui leur manque), d'une
  viscosité additionnelle compatible (0.21), d'un critère de rupture
  compatible, et de ses options. Aperçu du texte exact avant insertion.

**Type de matériau (0.13).** Le type est choisi à la **création** d'un
matériau. Il décide de ce qui est affiché et de ce qui est proposé :

| Type | Onglets affichés | Lois proposées à l'insertion |
|---|---|---|
| Élasto-plastique (métal) | Général, Élasticité, Thermique, Filtrage, Johnson-Cook, J-C essai, Cowper-Symonds, LAW36, BIQUAD | LAW1, LAW2 (deux formes), LAW44, LAW36 |
| Élastomère | Général, LAW62, Élastomère, Viscosité (Prony) | LAW42 (Mooney-Rivlin, Néo-Hooke, Ogden), LAW92, LAW69, **LAW62** |
| Mousse | Général, LAW33, LAW35, LAW88, **LAW70**, LAW62, Viscosité (Prony) | LAW33 (deux variantes), LAW35, LAW88, **LAW70**, **LAW62** |
| Explosif (matériau réactif) | Général, LAW97 | LAW97 (JWLB) |

Depuis la 0.21, une loi peut appartenir à **plusieurs types** (clé `types` du
fichier de règles) : LAW62 est proposée aux mousses et aux élastomères, et son
onglet s'affiche pour les deux.

Le groupe **Général** (masse volumique, coefficient de Poisson) est commun à
tous : ces valeurs ne se saisissent qu'une fois. Le module d'Young, lui, n'est
lu par aucune loi hyperélastique : il est dans un onglet propre aux
élasto-plastiques.

Changer le type d'un matériau existant est possible, et **n'efface rien** : les
valeurs des autres types sont masquées mais conservées dans le fichier, et
revenir au type précédent les réaffiche. RadEdit dit combien de valeurs sont
concernées avant de le faire. Un matériau d'une bibliothèque antérieure à la
0.13 n'a pas de type : tout lui est affiché, et toutes les lois lui sont
proposées, jusqu'à ce qu'un type lui soit donné.

Ajouter un type ne demande aucune modification du code : le déclarer dans
`[types]` du fichier de règles, puis l'inscrire dans les groupes et les lois
concernés.

**Lois disponibles (0.21) :**

| Loi | Carte | Données attendues |
|---|---|---|
| Élastique | LAW1 (ELAST) | E, nu |
| Johnson-Cook a/b/n | LAW2 (PLAS_JOHNS) | a, b, n, et effets de vitesse et de température |
| Johnson-Cook depuis un essai | LAW2, Iflag = 1 | limite d'élasticité, UTS, déformation à UTS |
| Cowper-Symonds | LAW44 (COWPER) | A, B, n, C, P |
| Tabulée par vitesse | LAW36 (PLAS_TAB) | un faisceau de courbes, une par vitesse de déformation |
| Mooney-Rivlin | LAW42 (OGDEN) | C10, C01 |
| Néo-Hooke | LAW42 (OGDEN) | C10 |
| Ogden (3 paires) | LAW42 (OGDEN) | mu_i, alpha_i |
| Arruda-Boyce | LAW92 | mu, D, lambda_m |
| Ajusté sur un essai | LAW69 | une courbe d'essai uniaxial |
| Mousse élasto-plastique | LAW33 (FOAM_PLAS) | E, A/B/C ou une courbe d'écoulement, P0, Phi |
| Mousse, squelette visqueux | LAW33, Ka = 1 | idem, plus E1, E2 et les deux viscosités (obligatoires), Et |
| Mousse visco-élastique | LAW35 (FOAM_VISC) | E, nu, E1, E2, n, C1 à C3 ou une courbe de pression |
| Mousse hyperélastique tabulée | LAW88 | un faisceau de courbes de charge, décharge facultative |
| **Mousse tabulée (0.21)** | **LAW70 (FOAM_TAB)** | **E0, Emax, un faisceau de courbes de charge, un faisceau de décharge facultatif** |
| **Visco-hyperélastique (0.21)** | **LAW62 (VISC_HYP)** | **une série (mu_i, alpha_i, nu_i), une série de Maxwell (gamma_i, tau_i) facultative** |
| **Explosif réactif (schéma 0.9)** | **LAW97 (JWLB)** | **masse volumique seule obligatoire ; P0, PSH, IBFRAC, D, PCJ, E0, Omega, C, A1 à A5, R1 à R5, AL1 à AL5, BL1 à BL5, RL1 à RL5 facultatifs** |

Critère de rupture : `/FAIL/BIQUAD`, en carte générale ou avec **mise à
l'échelle selon la taille d'élément** — la courbe de facteurs est alors écrite
en `/FUNCT`, avec un identifiant libre, et référencée par `FCT_IDEL`. Il
s'applique aussi à LAW36.

**Viscosités additionnelles (0.21).** Une `/VISC` complète une loi qui n'a pas
de viscosité propre. Elle porte l'identifiant du `/MAT` et est écrite juste
après lui (ordre : `/MAT`, `/VISC`, `/FAIL`, puis les `/FUNCT`). Les termes
sont saisis **une fois par matériau**, dans l'onglet « Viscosité (Prony) » ; le
choix aucune / PRONY / LPRONY se fait à l'insertion.

| Viscosité | Carte | Termes saisis |
|---|---|---|
| Prony | `/VISC/PRONY` | G_i et tau_i ; K_i et tau_ki facultatifs ; K_v |
| Prony en rapport de raideur, Form = 1 | `/VISC/LPRONY` | gamma_i, tau_i ; la raideur de la loi est la raideur à long terme |
| Prony en rapport de raideur, Form = 2 | `/VISC/LPRONY` | gamma_i, tau_i ; la raideur de la loi est la raideur instantanée |

- Lois compatibles : LAW69, LAW70, LAW88, LAW92. **LAW42 et LAW62 n'en
  reçoivent jamais** : elles ont leurs propres termes de Prony, et une `/VISC`
  en plus doublerait la viscosité.
- `/VISC/PRONY` attend beta_i = 1/tau_i. On saisit **tau_i** (comme pour LAW62
  et LPRONY), et RadEdit écrit l'inverse, après conversion dans les unités du
  deck. Un tau nul est refusé.
- `/VISC/PRONY` n'est prise en charge que par termes (Itab = 0). Les courbes
  de relaxation ou DMA (Itab = 1 ou 2) ne le sont pas.
- `/VISC/LPRONY` n'est utilisable qu'avec une formulation en déformation
  totale (`Ismstr = 10` ou `12` dans `/PROP/SOLID`). Ismstr automatique ne
  convient pas avec LAW70. RadEdit ne peut pas le vérifier depuis la bibliothèque. Le `.cfg` ne dit pas quelles lois acceptent
  Form = 1 : à vérifier dans la documentation de la loi avant le premier
  calcul.

**Séries (0.21).** Une série est un tableau de longueur variable : une ligne
par terme, une colonne par grandeur (les couples mu/alpha de LAW62, les termes
de Prony). Son nombre de termes (N, M) est calculé, jamais saisi. Une colonne
marquée « (facultatif) » peut rester vide : son champ est écrit blanc, pas à
zéro. Une colonne obligatoire vide est refusée en la nommant. Le collage depuis
un tableur admet un bloc qui n'a que les colonnes obligatoires.

**Trois façons d'écrire un faisceau ou une série.** LAW36 et LAW62 rangent
leurs valeurs dans des **listes de cellules** (cinq par ligne) ; LAW70, LAW88
et les `/VISC` écrivent **une ligne entière par courbe ou par terme**. Le
fichier de règles couvre les deux, et la forme vient du `.cfg`.

**LAW70 (0.21).** Format relevé dans le `.cfg` (FORMAT radioss2019, le plus
récent). Les courbes de charge, puis de décharge, sont numérotées à la suite :
pour le nez du SIR-X, 7001 à 7005 puis 7006. Les facteurs d'échelle (Fscale)
sont laissés **vides**, comme pour LAW88 : les ordonnées sont déjà converties
dans l'unité de contrainte du deck. E0 est obligatoire (il n'est pas déduit
des courbes). La courbe de traction (Itens = 1) n'est pas prise en charge.
RadEdit écrit les points tels que saisis : la convention de signe attendue par
LAW70 est à vérifier dans sa documentation.

**LAW97 (schéma 0.9).** Explosif réactif, type « Explosif ». Seule la masse
volumique est obligatoire (le Starter exige `MAT_RHO > 0`) ; tous les autres
champs restent facultatifs. Un `RHO_O` vide laisse le Starter prendre la masse
volumique initiale. La carte `/MAT/LAW97` compte neuf lignes de données :
titre, densité, puis `P0`/`PSH`/`IBFRAC`, `D`/`PCJ`/`E0`/`Omega`/`C` et les cinq
familles `A`, `R`, `AL`, `BL`, `RL`. `IBFRAC` vaut 0, 1 ou 2. Les sous-objets
du `.cfg` (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`, `/EULER`, `/EOS`) ne sont pas
écrits. Aucune viscosité ni critère de rupture n'est proposé à LAW97. Vérifiée
par composition sur les `.cfg` réels 2025 et 2026 ; pas encore essayée dans le
Starter.

**Mousses (0.15).** LAW33 est proposée en deux modèles : sans viscosité, et
avec squelette visqueux (Ka = 1). La ligne des coefficients visqueux n'est lue
par le starter que dans le second cas ; deux modèles évitent une ligne
conditionnelle qu'une valeur oubliée décalerait. Les courbes de LAW88 sont des
grandeurs **conventionnelles**, contrairement à celles de LAW36 qui sont des
grandeurs vraies ; en compression, elles sont négatives.

**LAW36 et les faisceaux de courbes (0.11).** Un faisceau est une famille de
courbes repérées chacune par une vitesse de déformation. Chaque courbe devient
une `/FUNCT` d'identifiant libre ; RadEdit remplit lui-même `NFUNC`, la liste
des identifiants et la liste des vitesses, converties dans les unités du deck.
Les facteurs d'échelle sont laissés **vides** à dessein : le starter y lit
alors « une unité de contrainte du deck », et les ordonnées ayant déjà été
converties dans cette même unité, le facteur juste est exactement 1.

**Numérotation des `/FUNCT` (0.21).** La première fonction est proposée à
**7001** (`premier_id` de `[fonction]` dans le fichier de règles), ou au-dessus
du plus grand identifiant de fonction du deck s'il est déjà plus grand. Elle
reste modifiable à l'insertion.

Les courbes sont **contrainte vraie en fonction de la déformation plastique**.
RadEdit ne transforme rien : passer d'un essai conventionnel aux grandeurs
vraies est un choix de modélisation, faux au-delà de la striction.

**Élastomères.** Mooney-Rivlin et Néo-Hooke sont écrits en Ogden, la seule
forme que connaît LAW42 : RadEdit applique mu_1 = 2.C10 avec alpha_1 = 2, et
mu_2 = -2.C01 avec alpha_2 = -2. Le coefficient de Poisson fixe la
compressibilité : plus il approche 0,5, plus le pas de temps explicite est
petit.

**Collage depuis un tableur (0.11).** Les tableaux de points acceptent un
collage direct : tabulation, point-virgule ou espaces comme séparateurs, et la
**virgule est toujours décimale**. Une première ligne non numérique est traitée
comme un en-tête. Pour un faisceau, trois colonnes : vitesse, x, y ; les points
de même vitesse forment une courbe, et les courbes sont triées par vitesse à
l'enregistrement. L'ordre des points dans une courbe est conservé tel quel,
pour qu'une saisie fautive se voie.

**Unités.** Les valeurs sont saisies dans des unités lisibles (GPa, kg/m3,
1/s…) et **converties à l'insertion dans les unités d'entrée du deck**, lues
dans sa carte `/BEGIN` selon la règle exacte du starter (`unit_code.F`).

Si `/BEGIN` est absent (fichier inclus) ou ne déclare pas d'unités, RadEdit
propose les unités déclarées par `unites_par_defaut` dans `rad_config.ini`
(livré avec **Mg mm s**, le système usuel des decks en millimètres, où l'unité
de contrainte est le MPa). La boîte d'insertion dit alors en rouge que ces
unités sont une valeur par défaut à vérifier. Un `/BEGIN` lisible l'emporte
**toujours** : ouvrir un deck en g-mm-ms l'écrit bien en g-mm-ms. Clé laissée
vide : aucune unité proposée, et insertion impossible tant qu'elles ne sont pas
saisies. La température n'est jamais convertie
(RADIOSS n'a pas d'unité de température) : elle est donnée en kelvins.

**Deux fichiers**, pour la même raison que `rad_config.ini` / `rad_favoris.json` :

| Fichier | Contenu | Écrit par |
|---|---|---|
| `rad_materiaux_lois.toml` | règles : paramètres, unités, rangement dans les champs des cartes | à la main uniquement |
| `rad_materiaux.json` | données : les valeurs de chaque matériau, chacune avec son unité | l'éditeur de bibliothèque |

`rad_materiaux.json` passe au **format 4** (séries) au premier enregistrement.
Les formats 1 à 3 restent lus tels quels : une mousse créée avant la 0.21
s'ouvre sans erreur, ses onglets LAW70 et LAW62 simplement vides.

**Import et export de matériaux (0.22).** Boutons « Importer… » et
« Exporter… » sous la liste de l'éditeur de bibliothèque. Le fichier d'échange
a le format exact de `rad_materiaux.json`, décrit avec un exemple complet dans
**`rad_materiaux_format.md`** : un matériau peut être écrit à la main ou par
un tableur, puis importé. Mêmes règles que pour les contacts :

- l'export écrit les matériaux cochés (fiche en cours comprise, même non
  enregistrée) et refuse d'écrire sur `rad_materiaux.json` ;
- à l'import, un nom déjà pris devient « nom (importé) » ; remplacer un
  matériau existant se choisit explicitement, ligne par ligne ;
- l'import va dans la liste de l'éditeur : il faut **Enregistrer** pour le
  garder. Le fichier importé n'est jamais modifié ;
- une valeur dont l'unité est inconnue, ou d'une autre dimension, est retirée
  et signalée, jamais réinterprétée. Depuis la 0.22, cette règle s'applique
  aussi aux cellules des séries, au chargement comme à l'import ;
- un paramètre ou une série inconnus du schéma local sont conservés tels
  quels, et réexportés.

Ajouter une loi scalaire se fait dans le `.toml`, **sans toucher au code** :
ses paramètres, un groupe d'onglet, un `[modeles.x]` qui dit quel paramètre va
dans quel champ du `.cfg`. RadEdit vérifie la cohérence du fichier au démarrage
et dit précisément ce qui ne va pas ; un schéma invalide désactive la
bibliothèque sans empêcher RadEdit de démarrer.

Les largeurs et positions ne sont **jamais** écrites dans le schéma : elles
viennent des `.cfg` de la version déclarée. Si un champ à remplir n'existe pas
dans cette version (IREG avant radioss2026, par exemple), l'insertion est
refusée en le nommant.

**Valeurs livrées** : masse volumique, module d'Young et coefficient de Poisson
de huit matériaux courants (aciers S235, S355, 42CrMo4, 304L ; aluminiums 6061-T6
et 7075-T6 ; Ti-6Al-4V ; cuivre). Ce sont des **valeurs usuelles de manuel**, à
confirmer sur la fiche matière ; aucun paramètre de loi ou de rupture n'est
fourni, ni aucun élastomère : ils dépendent de la nuance, de l'état et de la
calibration.

Quand une carte n'est pas décrite, RadEdit **le dit** et retombe sur des
repères à pas fixe. Il n'invente jamais de noms de champs : un repère de colonne
faux serait pire que pas de repère.

### Deux refus délibérés

**RadEdit ne tronque jamais une valeur.** Une saisie trop longue pour son champ
fait échouer l'insertion avec un message nommant le champ. Un module d'Young de
1250000 tronqué à 125000 dans un champ de six caractères serait accepté par le
starter sans erreur et donnerait un calcul faux qui tourne jusqu'au bout.

**RadEdit ne reformate jamais une valeur.** « 1E30 » reste « 1E30 » et « .29 »
reste « .29 ». Passer par un nombre flottant les changerait en « 1e+30 » et
« 0.29 » : deux modifications non demandées.

---

## 4. Couverture mesurée

Sur les 166 decks de test livrés avec OpenRADIOSS (`qa-tests/miniqa`), en visant
`radioss2026` :

| | Mots-clés reconnus | Lignes de données décrites |
|---|---|---|
| Starter (`_0000.rad`) | 99,6 % | 97,2 % |
| Moteur (`_0001.rad`) | 100 % | 2 % (voir §2) |

Ce corpus sert de mesure de référence. Il est varié et indépendant des
habitudes d'un utilisateur particulier : mesurer sur ses propres fichiers
donnerait un chiffre flatteur et peu représentatif. Ces decks sont sous licence
CC BY-NC 4.0 (usage non commercial).

```
python rad_rapport.py <dossier> --detail
```

À relancer après toute modification de `rad_cartes.py` ou `rad_deck.py` : c'est
ce qui détecte une régression que les tests unitaires ne verraient pas.

---

## 5. Tests

```
Lancer_tests.bat
```

**740 tests attendus** (738 exécutés, 2 ignorés faute d'installation), dont 117 sur l'interface elle-même. Chaque test construit sa propre arborescence temporaire ; aucun ne
dépend d'une installation d'OpenRADIOSS ni de la machine — sauf un, qui compose
toutes les lois de la bibliothèque (avec BIQUAD et avec chaque viscosité
compatible) avec le VRAI catalogue désigné par
`rad_config.ini` (et un second, 0.17, qui compose la recette de contact
balistique sur ce même catalogue), et qui est ignoré (« skipped ») si l'installation est absente.
**Le lancer au moins une fois sur la machine réelle** : c'est lui qui vérifie
le nom (`VISC_PRONY`, `VISC_LPRONY`) sous lequel l'index range les deux viscosités.

Les tests d'interface échouent aussi si une exception est levée dans un signal
Qt : PySide6 se contente de l'imprimer, et le test passerait sinon.

**Un seul test lit la bibliothèque du dossier**, et il ne suppose rien de son
contenu : le fichier appartient à l'utilisateur, qui y met ses matériaux, de
n'importe quel type et parfois à moitié saisis. Il vérifie seulement ce qui
casserait RadEdit — fichier illisible, nom qu'un titre de carte ne peut pas
porter, type ou unité que le schéma ne connaît plus. En 0.15, deux tests
exigeaient au contraire que tout matériau ait un module d'Young et soit
élasto-plastique : ajouter un caoutchouc faisait échouer la suite.

`pytest.ini` limite la collecte aux `test_rad_*.py` de ce dossier ; sans lui,
pytest descendrait dans le dossier `python\` et dans les outils voisins. **Un nouveau
fichier de tests doit s'appeler `test_rad_<sujet>.py`.**

Les plus importants protègent :

- qu'un fichier lu puis réécrit ressorte **identique octet pour octet**, y
  compris en CRLF, sans saut de ligne final, ou contenant des octets non
  décodables en UTF-8. Le rapport de couverture refait ce contrôle sur chaque
  fichier d'un corpus, ce qu'aucun test unitaire ne peut couvrir ;
- qu'une valeur trop longue pour son champ soit refusée, jamais tronquée ;
- qu'une carte composée par RadEdit soit relue correctement par son propre
  analyseur — c'est ce qui garantit que les deux modules parlent des mêmes
  colonnes ;
- que `/PROP/TYPE1` ne soit jamais décrit par `/INTER/TYPE1` — l'alias `TYPE1`
  existe dans les deux familles, et une recherche naïve renvoie l'une pour
  l'autre en silence ;
- que le gabarit de titre `%-100s` n'avale pas une ligne de nombres ;
- que la chaîne de versions ne soit jamais triée ;
- que les espaces littéraux d'un gabarit (« %20lg          %10d ») soient
  comptés comme colonnes vides — ignorés avant 0.10, ils décalaient sans message
  264 gabarits sur 4010, dont `/INTER/TYPE2` ;
- que les codes d'unités de `/BEGIN` soient lus comme le starter les lit, et
  que le `/BEGIN` d'un fichier l'emporte toujours sur les unités par défaut ;
- que changer le type d'un matériau masque les valeurs des autres types sans
  jamais les effacer du fichier ;
- que la bibliothèque choisisse la ligne de Johnson-Cook et non celle de
  Zerilli, présentes dans la même carte ;
- que LAW88 écrive une ligne par courbe de charge, et son commentaire une seule
  fois ;
- que Mooney-Rivlin soit bien écrit en Ogden, et que le paramètre de
  compressibilité d'Arruda-Boyce, inverse d'une pression, soit converti dans le
  bon sens ;
- que les lignes de mu_6 à mu_10 de LAW42, absentes avant radioss2026, soient
  écrites vides quand elles existent — les omettre décalerait la ligne des
  alpha, que le starter lit par position ;
- (0.21) que la carte LAW70 du nez SIR-X sorte exactement comme le classeur,
  en Mg-mm-s et en kg-mm-ms, sans facteur d'échelle qui convertirait deux fois ;
- (0.21) que les listes de LAW62 soient écrites dans l'ordre du `.cfg` (mu,
  alpha, gamma, tau, nu), et qu'un nu_i vide reste blanc ;
- (0.21) que beta_i de `/VISC/PRONY` soit bien 1/tau_i dans les unités du
  deck, et qu'aucune `/VISC` ne soit proposée à LAW42 ni à LAW62 ;
- (schéma 0.9) que LAW97 sorte en neuf lignes, avec la densité seule quand rien
  d'autre n'est saisi, que `RHO_O` reste blanc quand il est vide, qu'une densité
  nulle ou négative soit refusée, et que ni viscosité ni rupture ne lui soient
  proposées ;
- qu'une configuration incomplète fasse échouer le démarrage avec un message,
  plutôt qu'un fonctionnement à moitié.

---

## 6. Ce que RadEdit ne fait pas encore

- Pas de recherche, pas de remplacement. L'annulation est celle de Qt.
- Une carte insérée au milieu d'un bloc (dans un `/NODE`, par exemple) coupe ce
  bloc en deux : les lignes qui suivent deviennent les lignes de données de la
  carte insérée. RadEdit ne l'empêche pas — le point d'insertion appartient à
  l'utilisateur — mais `Ctrl+Z` retire tout le bloc d'un coup.
- Une carte `/FUNCT` d'un deck est décrite par la mauvaise entrée du catalogue
  (`/DAMP/FUNCT`, qui porte le même alias) : la règle de colonnes y est fausse.
  La bibliothèque de matériaux n'est pas concernée (elle cherche par famille).
  Correctif à décider : il touche la recherche de `rad_deck`.
- Même famille de défaut, relevé en 0.17 : `/SURF/PART/EXT/101` et
  `/SURF/PART/ALL/101` sont décrits par `/SURF/PART` (`SETS/surf.cfg`) au lieu
  de leur propre description. Sur les lignes de liste de pièces, la règle
  affiche probablement des étiquettes fausses. La bibliothèque de contacts
  n'est pas concernée (elle cherche d'abord l'alias complet `SURF_PART_EXT`).
- Bibliothèque de contacts : l'insertion ne réutilise pas une surface déjà
  présente dans le deck, même si elle contient exactement les mêmes pièces
  (prévu plus tard) ; pièces détectées par leur identifiant et leur titre seulement (`/PART` n'est pas
  décrit par le catalogue radioss2026) ; dix identifiants de pièces par ligne
  de surface, d'après la largeur par défaut des `.cfg`, à confirmer sur un deck.
- Bibliothèque de contacts : une ligne d'interface décochée n'est **pas
  écrite du tout**, elle n'est pas remplacée par une ligne blanche. RADIOSS
  lisant une `/INTER` par position, décocher une ligne obligatoire décale les
  suivantes. L'éditeur ne sait pas quelles lignes sont conditionnelles (les
  variantes des `.cfg` ne sont pas interprétées) : c'est à l'auteur de la
  recette de ne retirer que les lignes conditionnelles. Voir
  `rad_contacts_format.md`, section 4.
- Bibliothèque, import : les unités des axes de courbes et de faisceaux ne
  sont contrôlées qu'à l'insertion (refus nommé), pas à la lecture du
  fichier importé.
- Bibliothèque : pas de courbe de traction pour LAW70 (Itens = 1) ; pas de
  `/VISC/PRONY` par courbes de relaxation ou DMA (Itab = 1 ou 2) ; pas de
  `M_FLAG = 99` pour BIQUAD ; pas de courbes facultatives de LAW36 (`fct_IDp`,
  `Fct_IDE`) ; pour LAW88, ni amortissement (SGL, SW, ST, G, SIGF) ni
  endommagement (KFAIL, GAM1, GAM2), dont les lignes sont écrites vides ; pas
  de capture d'une carte `/MAT` du deck vers la bibliothèque. Les termes Ogden
  de LAW42 restent en trois paires fixes (ils ne sont pas passés en série).
  LAW97 n'écrit pas ses sous-objets (`/HEAT`, `/THERM_STRESS`, `/ALE_MAT`,
  `/EULER`, `/EOS`).
- Bornes physiques non contrôlées (nu < 0,5, Emax ≥ E0, gamma ≥ 0…) : les plages
  usuelles sont dans les bulles d'aide, et le starter les vérifie lui-même.
- `mu_max` de LAW62 : le `.cfg` le déclare en dimension « eddyviscosity » ;
  RadEdit le traite comme une viscosité (contrainte × temps), comme la
  documentation. À vérifier avant de le renseigner (vide, il vaut 1e30).
- Les `.cfg` ne décrivent `/FUNCT` que pour les versions cibles récentes :
  viser radioss2017 ou radioss2018 dans `rad_config.ini` rend impossible toute
  insertion de courbe, avec un refus explicite. Sans effet ici, la version
  ciblée étant radioss2026.
- L'onglet « Élastomère » est long : seize champs et une courbe, à faire
  défiler. Les trois modèles qu'il couvre (Mooney-Rivlin et Ogden,
  Arruda-Boyce, ajustement LAW69) y sont à la suite, sans séparation.
  Le schéma est validé contre les `.cfg` radioss2026 ; pour une version plus
  ancienne, une ligne finale non écrite par la bibliothèque (ex. `fct_IDp` de
  LAW44 en 2020) est laissée à l'appréciation du starter.
- Pas de validation de cohérence entre cartes : un `/PART` renvoyant à une
  `/PROP` inexistante n'est pas signalé, un `/INCLUDE` n'est pas suivi. C'est le
  chantier suivant, et il demande un modèle du deck entier, pas seulement une
  analyse ligne par ligne.
- L'analyse est synchrone : sur un maillage de plusieurs centaines de milliers
  de lignes, l'ouverture fige la fenêtre. Le seuil `seuil_analyse` du `.ini`
  limite les dégâts en désactivant l'analyse — et donc le repli — au-delà.
- Après une modification du texte, les replis en cours sont abandonnés : les
  cartes ont pu se décaler, et conserver un repli décalé masquerait les
  mauvaises lignes.
- L'OUVERTURE reste synchrone : environ une seconde pour 145 000 lignes, plus une
  seconde de chargement du catalogue au démarrage. C'est délibéré — le repli
  automatique dépend de l'analyse et doit être en place avant l'affichage. Les
  réanalyses suivantes, elles, sont en tâche de fond.
- Le binding pyside6-scintilla est jeune. Un défaut est déjà connu : ses méthodes
  acceptant des octets échouent, ce qui impose de passer par des chaînes (voir
  §8).

---

## 7. Composant d'édition et encodage

RadEdit utilise **Scintilla**, le moteur de Notepad++, via `pyside6-scintilla`.
Les versions 0.1 à 0.4 utilisaient `QPlainTextEdit` et n'ont jamais pu tenir un
deck réel : `QTextDocument` crée un objet par ligne, et replier un bloc
invalidait la mise en page de soixante-cinq mille d'entre eux. Mesures sur le
même fichier de 145 299 lignes :

| | QPlainTextEdit | Scintilla |
|---|---|---|
| Ouverture complète | 15 s | **1,2 s** |
| Replier un bloc de 90 000 lignes | gel de 30 s | **0,03 s** |
| Tout replier | inutilisable | 0,004 s |

**Point délicat, à lire avant de toucher à l'éditeur.** Le binding n'accepte que
des chaînes Python, qu'il encode en UTF-8 : toutes ses méthodes prenant des
octets échouent sur un défaut de shiboken. La chaîne reste néanmoins juste grâce
à `setCodePage(65001)`, qui fait compter les colonnes en caractères — un
caractère de notre texte latin-1 valant un octet du fichier, donc une colonne
pour RADIOSS.

`setCodePage(0)` serait faux et décalerait toutes les colonnes après un accent.
Un test le vérifie (`test_colonne_compte_les_caracteres_pas_les_octets`).

---

## 8. Pour reprendre le développement

Chaque module commence par un en-tête « CONTEXTE POUR REPRISE DU CODE » donnant
son rôle, sa place et ses invariants numérotés :

| Module | Rôle | Invariants |
|---|---|---|
| `rad_config.py` (dans `SimulHub\radcoeur\` depuis le lot 6b de SimulHub) | lit `rad_config.ini`, résout les chemins | N1–N6 |
| `rad_cartes.py` | lit les `.cfg`, construit le catalogue | C1–C11 (C6 revu en 0.3, C10 ajouté en 0.4, C11 en 0.5) |
| `rad_deck.py` | analyse un texte, ne touche à aucun fichier | D1–D6 |
| `rad_fichier.py` | **seul module qui lit et écrit des `.rad`** | F1–F5 |
| `rad_insertion.py` | fabrique le texte d'une carte, point d'insertion | S1–S7 (S7 revu en 0.3) |
| `rad_unites.py` | codes d'unités du starter, lecture de `/BEGIN`, conversion | U1–U5 |
| `rad_materiaux.py` | schéma, bibliothèque (**seul à écrire `rad_materiaux.json`** et les exports de matériaux), composition, import et export | M1–M11 (M1 réécrit et M11 ajouté en 0.6 du module) |
| `rad_contacts.py` | recettes de contact (**seul à écrire `rad_contacts.json`**), recensement, identifiants, composition | K1–K11 (K1 réécrit en 0.18, K9 revu et K11 ajouté en 0.19) |
| `rad_favoris.py` | lit et écrit `rad_favoris.json` | V1–V5 |
| `rad_reglages.py` | **seul module qui écrit `rad_config.ini`** | R1–R6 |
| `rad_gui.py` | interface Scintilla, aucune logique de langage | G1–G19 (G19 ajouté en 0.18 du module) |
| `rad_gui_contacts.py` | éditeur de recettes de contact, import et export, assistant d'insertion | E1–E12 |
| `rad_rapport.py` | mesure de couverture et contrôle F1 | P1–P3 |
| `rad_racine.py` | (0.25) rend le paquet `radcoeur` trouvable pour un Python ordinaire | Q1–Q2 |

Depuis la 0.25, `rad_cartes`, `rad_deck`, `rad_fichier`, `rad_insertion`, `rad_unites`,
`rad_materiaux` et `rad_contacts` sont dans `SimulHub\radcoeur\` (règles du paquet :
`radcoeur/__init__.py`, RC1–RC4). Ils gardent leurs invariants ; s'y ajoutent
M12 et K12 (bibliothèques gardées dans ce dossier). `rad_installation.py` est retiré.

Ces invariants sont la règle du jeu : une demande qui en contredit un doit être
discutée avant d'être codée.

Deux d'entre eux commandent tout le reste :

- **D1 / F1** — l'éditeur ne reformate jamais, et un fichier non modifié
  ressort identique octet pour octet.
- **F6** — avant chaque enregistrement, les octets qui partiraient sur le disque
  sont relus et comparés au texte affiché. S'ils diffèrent, l'écriture est
  refusée. Ajouté après qu'un bug de fins de ligne a corrompu un deck réel sans
  que rien ne le montre à l'écran.
- **D2 / G5** — aucune description approximative. Une carte non comprise ne
  reçoit pas d'aide, et l'interface le signale.
- **S1** — aucune troncature silencieuse. Refuser vaut mieux que raccourcir.

Un point de conception à connaître avant de toucher à `rad_fichier.py` : les
`.rad` sont lus et écrits en **latin-1**, pas en UTF-8. RADIOSS compte ses
colonnes en octets ; en UTF-8, un caractère accentué occupe deux octets pour un
seul caractère Python et décalerait toutes les positions calculées. En latin-1,
un octet vaut un caractère, le décodage ne peut pas échouer et l'aller-retour
est exact. Ce choix ne peut pas être changé sans revoir tout le calcul des
colonnes.
