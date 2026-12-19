# SimulHub — contexte de projet

*Document de connaissance du projet. Il résume le besoin, les décisions prises
et l'état d'avancement. À relire et à corriger quand une décision change :
c'est lui qui évite de refaire les mêmes discussions.*

État : **version 6.6** (2026-12-19 : chantier mailleur, la règle de lecture seule est supprimée (décision de Louis), écriture encadrée des fichiers de pré-traitement, section 2 ; PrePoMax gardé pour la seule branche CalculiX, section 1 ; 6.5 (2026-12-18 : lot 6b, `rad_config.ini` de RadEdit seule source des réglages .rad pour SimulHub, section 7 ; 6.4 : lot 6a, fin de la lecture seule pour le seul starter .rad depuis la page Modèle, copie de travail et original dans `_inp2rad/`, section 2 ; 6.3 : chantier R, cœur de RadEdit partagé dans `radcoeur/` et un seul Python, section 7). Avant : la version 6 a refondu la conversion des animations :
une phase peut proposer **plusieurs outils interchangeables**, et la façon dont
un outil consomme ses entrées et produit ses sorties est décrite sur l'**outil**,
plus sur la phase. Le convertisseur VTKHDF de Kitware est l'outil par défaut des
animations, l'`anim_to_vtk` historique reste en repli. La version 6.1 rend
l'installation **indépendante de la lettre du disque** (section 3.1). La
version 6.2 ajoute le **mode réduit** : masquer SimulHub pendant un calcul long
en gardant une petite fenêtre de suivi (section 6). Elle ne touche ni au `.ini`,
ni au cœur, ni au lancement de processus.
**212 tests** passent.

> **Version 6.1 — portabilité de la lettre de disque.** Le SSD qui porte
> SimulHub ne reçoit pas la même lettre sur toutes les machines. Les chemins du
> `.ini` s'écrivent donc avec `{simulhub}`, `{disque}` et `{outils}`, et plus
> aucune lettre de disque ne doit y figurer. Voir section 3.1.

> **Rupture assumée en version 6.** Trois clés (`redirection`,
> `sous_dossier_sortie`, `parallelisable`) ont quitté `[phase:...]` pour
> `[outil:...]`. Un `hub_config.ini` d'avant la version 6 est **refusé au
> démarrage**, avec un message qui indique quoi déplacer. Voir section 5.

---

## 1. Le besoin

### Situation

Le pipeline enchaîne plusieurs outils indépendants. Depuis le modèle PrePoMax,
deux voies sont possibles, et **elles peuvent être suivies toutes les deux pour
la même étude** :

```
CAO / maillage   step, iges, brep, stl, inp, unv
   |             import
   v
PrePoMax         modèle et maillage            .pmx
   |
   +---- CalculiX, DANS PrePoMax
   |         calcul, puis lecture des résultats
   |         Les résultats restent DANS le .pmx :
   |         rien sur le disque n'atteste du calcul.
   |
   +---- OpenRADIOSS
             .inp        export depuis PrePoMax
             _0000.rad   starter, produit par INP2RAD (puis édité à la main)
             _0001.rad   moteur, idem
                |        calcul -> listings _0000.out, _0001.out
                v
             Axxx / Txx  animations et courbes brutes
                |        conversion (VTKHDF ou anim_to_vtk ; th_to_csv)
                v
             .vtkhdf / .vtk / .csv -> ParaView / tableur
```

Chaque étape a son exécutable, ses options et ses variables d'environnement.
Les fichiers d'une même étude sont nombreux et nommés de façon très proche.

### Ce qui coûte du temps, par ordre d'importance

1. Chercher les bons fichiers dans une arborescence de dossiers.
2. Retrouver les applications et convertisseurs, dispersés dans plusieurs
   installations portables.
3. Taper des lignes de commande à la main, avec les bons chemins et les bonnes
   variables d'environnement.
4. Refaire les mêmes tâches répétitives après chaque calcul, en particulier la
   conversion des dizaines de fichiers d'animation.

### Objectif

Un point d'entrée unique qui sait où sont les études, ce que contient chacune,
où elle en est, avec quoi ouvrir chaque fichier, et qui sait lancer les étapes
non interactives — seul, en lot, et sur plusieurs études à la fois.

### Ce qui n'est pas l'objectif

- Piloter PrePoMax ou ParaView de l'intérieur. (v6.6) **Remplacer PrePoMax
  est devenu un objectif pour la branche OpenRADIOSS** (décision de Louis du
  2026-12-19, chantier « mailleur intégré », Gmsh) : PrePoMax n'est gardé que
  pour la branche CalculiX. La vue 3D maison remplace déjà ParaView au
  quotidien, ParaView restant en secours.
- Refaire un PLM (révisions, verrous, nomenclatures) : c'est FreePLM, séparé.
- Gérer une base de données. Le disque reste la source de vérité pour ce qui
  existe ; les rares fichiers écrits par SimulHub portent ce que le disque ne
  peut pas dire (voir sections 5 et 11).

### Critères de réussite

- Ne plus ouvrir l'explorateur pour démarrer ou reprendre une étude.
- Retrouver en moins d'une minute une étude vieille de plusieurs semaines.
- Savoir en un coup d'œil où en est une étude, y compris côté CalculiX.
- Convertir tous les résultats d'un calcul en une action, sans ligne de commande.
- Lancer un calcul, aller travailler sur une autre étude pendant ce temps.
- Transmettre une étude complète en copiant son dossier, ou en l'exportant.

---

## 2. Contraintes

- **Poste sans droits administrateur.** Installation portable uniquement.
  Arborescence : dossier racine `SimulHub\`, interpréteur à
  `SimulHub\WPy64-313130\python\python.exe`, applications dans
  `SimulHub\outils\<nom>\`. Le nom du dossier WinPython dépend de sa version ;
  il n'apparaît que dans les `.bat`.
- **Windows** en usage réel, cœur indépendant du système autant que possible
  (pathlib, pas de commande shell).
- **Écriture encadrée (v6.6).** La règle de lecture seule sur les dossiers
  d'études est **supprimée** (décision de Louis du 2026-12-19 : trop
  contraignante pour le pré-traitement intégré). Ce qui reste la règle :
  - SimulHub ne modifie **jamais un résultat ni un listing**, et ne supprime
    rien hors de l'archivage-purge encadré (section 11).
  - Il peut **créer ou modifier ses propres fichiers de pré-traitement**
    (fichier modèle SimulHub `.shm` depuis le lot M2 du mailleur ; maillage et
    starter aux lots suivants), sur demande explicite (« Enregistrer »), par
    écriture atomique (fichier temporaire puis remplacement), relue et
    contrôlée. Nom et emplacement viennent de `hub_config.ini`.
  - Un fichier qu'il n'a pas écrit lui-même (starter converti par inp2rad,
    fichier tapé à la main) n'est modifié que par `radcoeur.rad_fichier`
    (écriture atomique, sauvegarde dans `_radedit`, contrôle de fidélité,
    refus si le fichier a changé sur le disque) : c'est le cas du **starter
    .rad** depuis la page Modèle (v6.4, lot 6a). L'**original** de la
    conversion inp2rad est rangé dans `_inp2rad/` (choix de Louis du
    2026-12-18), et une reconversion ne remplace plus une copie de travail
    modifiée.
- **Volume.** ~20 études par projet, jusqu'à 500 fichiers pour les plus grosses,
  en majorité des animations. Local sur SSD externe : la latence disque n'est
  pas le facteur, le nombre de lignes affichées et le débit d'écriture le sont.
- **Objectif d'apprentissage.** À qualité comparable, préférer la solution qui
  fait travailler une pratique nouvelle : tests, séparation des couches, tâches
  de fond, configuration externalisée.

---

## 3. Le modèle positionnel

Décision structurante. **La position dans l'arborescence définit le sens ; le
contenu des fichiers n'a aucune influence.**

```
{disque}\Documents\Simulations\   racine       (niveau 0)
    boitier\                     PROJET       (niveau 1)
        boitier.step             fichier de projet, partagé
        chute_1m\                ETUDE        (niveau 2)
            geometrie\           sous-dossiers libres, absorbés dans l'étude
            modele\  calcul\  resultats\
            _simulhub\           état déclaré, ignoré du scan
            _archives\           archives de l'étude, ignorées du scan
    support_moteur\              PROJET
        vibration\               ETUDE
```

- **Projet** : un ensemble matériel. **Étude** : l'analyse d'une configuration.
  L'étude est l'unité de travail et de transmission.
- Tout ce qui est sous une étude lui appartient, à toute profondeur (jusqu'à
  `profondeur_etude`, 3 par défaut).
- Un fichier dans un projet appartient au projet, à aucune étude. Un fichier
  dans la racine n'appartient à rien : il est signalé au journal.
- Un dossier dont le nom commence par `_` est ignoré partout : c'est le seul
  moyen de ranger sans créer un projet ou une étude, et c'est ce qui rend
  invisibles `_simulhub\` et `_archives\`.

### Pourquoi les ancres ont été supprimées (version 2)

La version 1 devinait ce qu'était une étude via un fichier « ancre ». Abandonné :
une ancre en trop est visible et corrigeable, une ancre **manquante fait
disparaître une étude entière sans message**. Le coût d'erreur est asymétrique.
Avec le modèle positionnel, une étude ne peut pas disparaître.

### Ce que le modèle coûte

- Un projet ne peut pas avoir de sous-dossier ordinaire : tout dossier de
  niveau 2 est une étude. Ranger dans un projet impose le préfixe `_`.
- La géométrie est **copiée** dans chaque étude qui en part, donc dupliquée.
  Choix assumé : l'étude reste autonome et transmissible par simple copie.

---

### 3.1 Portabilité de la lettre de disque (version 6.1)

SimulHub vit sur un SSD externe. Branché sur une autre machine, ce disque reçoit
une autre lettre : `D:` devient `E:`. Tout chemin absolu écrit dans le `.ini`
devient alors faux — et **de la pire façon possible** : une racine introuvable
n'est pas une erreur bloquante (I10), donc SimulHub démarre normalement avec un
arbre de projets vide et une seule ligne dans le journal du scan. C'est le même
coût d'erreur asymétrique qui avait fait supprimer la notion d'ancre.

Trois variables de chemin, calculées au chargement à partir de l'emplacement
**réel** du `hub_config.ini` :

| variable | valeur | exemple |
|---|---|---|
| `{simulhub}` | dossier contenant le `.ini` | `E:\PortableApps\SimulHub` |
| `{disque}` | lecteur de ce dossier, **sans antislash final** | `E:` |
| `{outils}` | dossier des applications portables | `E:\PortableApps\SimulHub\outils` |

Elles valent dans `[general] dossier_outils`, dans `[racines]` et dans les
sections `[environnement:...]`. Une racine relative est résolue depuis le
dossier du `.ini`. Elles ne valent **pas** dans les `commande` des `[outil:...]`,
qui disposent déjà de `{outils}` et `{python}`.

```ini
[racines]
r1 = {disque}\Documents\Simulations
```

**Piège Windows.** `E:Documents` ne désigne pas `E:\Documents` mais le dossier
courant du lecteur `E:`. Le chemin obtenu dépendrait de l'endroit d'où le
programme a été lancé : faux de façon non reproductible. Une valeur qui porte un
lecteur sans racine est donc refusée au démarrage (I17).

**Corollaire sur l'interface.** La boîte de réglages affichait les valeurs
**résolues par le cœur** et réécrivait ce qu'elle affichait : ouvrir les
réglages et valider suffisait à remplacer `{outils}\OpenRADIOSS` par le chemin
du jour, sans message. C'est très probablement ainsi que des chemins `D:\...`
étaient apparus dans la section `[environnement:openradioss]`. Elle affiche
maintenant le **texte du fichier** (`lire_valeurs_ini`, R8 et G18) : ouvrir les
réglages et enregistrer sans rien changer laisse le `.ini` identique octet pour
octet.

**Limites assumées.** Le mécanisme suppose que les études sont sur le même
disque que SimulHub — ce qui est le cas. Des études réparties sur plusieurs
disques amovibles demanderaient une désignation par volume (GUID Windows), qui
rendrait le `.ini` illisible et n'a pas été retenue. Rien n'interdit non plus
d'écrire une lettre en dur : `r3 = C:\Simulations_locales` reste un usage
légitime pour une racine délibérément liée à une machine.

## 4. Une étude = un modèle (version 3)

Les **variantes** ont été supprimées. Elles regroupaient les fichiers par nom de
base, mais une seule suite de travail produisait trois groupes distincts
(`boitier` pour la géométrie, `chute_1m` pour le `.pmx`, `chute_1m_v1` pour les
`.rad`). La règle retenue :

> **Une étude contient un seul modèle, donc un seul `.pmx`. Si un calcul
> diffère, on crée une autre étude.**

Un seul `.pmx` est aussi une condition de cohérence : sinon rien ne garantirait
que les résultats OpenRADIOSS et CalculiX reposent sur le même modèle.

Conséquence assumée : deux calculs cohabitant par accident dans une même étude
ne sont plus distingués nulle part.

---

## 5. Le pipeline : un tronc, deux branches, des entrées et des sorties

Le déroulé du travail est décrit dans le `.ini`, pas dans le code.

```
TRONC (commun)         Géométrie ou maillage
                       Modèle PrePoMax
      |
      +-- BRANCHE CalculiX      Calcul CalculiX
      |                         Traitement des résultats
      |
      +-- BRANCHE OpenRADIOSS   Export .inp
                                Conversion INP2RAD et édition des .rad  (itératif)
                                Starter
                                Moteur
                                Conversion des animations
                                Conversion des courbes
                                Exploitation ParaView / tableur
```

- **Les branches ne se rejoignent jamais et coexistent.** Une même étude peut
  porter un calcul CalculiX et un calcul OpenRADIOSS. On ne choisit pas un
  parcours, il n'y a rien à déclarer.

### Entrées et sorties par phase (version 3.3)

Chaque étape déclare séparément les phases dont ses fichiers sont l'**entrée**
(`entree_de`) et celles dont ils sont la **sortie** (`sortie_de`). Une phase
affiche donc deux zones : ce qu'on lui donne, et ce qu'elle produit. Le starter
montre le `_0000.rad` qu'il consomme et le `_0000.out` qu'il produit. Un même
fichier apparaît en sortie d'une phase et en entrée de la suivante — c'est
normal, pas une anomalie.

`masquer_en_sortie` conserve le lien de production sans afficher les fichiers :
le moteur produit des centaines d'animations, mais les listerait de façon
illisible dans sa phase. Le lien reste déclaré pour un futur calcul de fraîcheur.

Une étape sans phase range ses fichiers dans « Autres fichiers ». Rien ne
disparaît.

### Faits observés et faits déclarés

Le disque dit ce qui **existe**, jamais ce qui est **terminé**. La branche
CalculiX ne laisse **aucune trace** : ses résultats restent dans le `.pmx`, dont
la date change à chaque enregistrement.

| couche | module | contenu |
|---|---|---|
| faits **observés** | `hub_core.py` | quels fichiers existent, à quelle date |
| faits **déclarés** | `hub_etat.py` | ce que l'utilisateur affirme avoir fait |

L'interface affiche les deux et **signale leur désaccord** (« déclaré terminé,
aucun fichier de sortie ») au lieu de le masquer. Seules les **sorties** sont
confrontées : une phase est contredite par ce qu'elle devait produire, jamais
par ce qu'on lui a donné. Limite acceptée : côté CalculiX, rien ne peut
contredire une case cochée à tort.

### Phases exécutables (versions 3.4 à 5)

Une phase décrit le **déroulé du travail**. Elle peut déclarer :
- `outil` : outil lancé par défaut sur ses fichiers d'entrée, via un bouton.
- `outils` : liste d'outils **interchangeables** pour cette phase, `outil`
  compris. Quand il y en a plus d'un, l'utilisateur choisit dans les réglages
  (voir plus bas). Absente, la phase n'a qu'un outil et se comporte comme avant.
- `ouvrir_sortie` : ouvre les fichiers produits à la fin (les listings).
- `enchainer` : phases lancées automatiquement à la suite (moteur -> conversions).

L'exécution est suivie : avancement ligne par ligne, code de retour, bouton
d'arrêt. **Rien n'est enchaîné après un échec.** Une confirmation d'écrasement
donnée dans l'interface est transmise à l'outil via `option_ecrasement`, pour
les outils qui protègent eux-mêmes leurs sorties (l'enveloppe inp2rad).

### Le comportement d'un outil vit sur l'outil (version 6)

Une phase dit **quoi** faire ; un outil dit **comment** il s'appelle. Ce qui
décrit la façon de consommer les entrées et de produire les sorties est donc
porté par la section `[outil:...]`, jamais par la phase. C'est la condition pour
que deux outils soient réellement interchangeables sous une même phase.

Un outil déclare deux axes indépendants :

| axe | valeurs | signification |
|---|---|---|
| `entree` | `fichier` (défaut) | une exécution par fichier d'entrée |
| | `groupe` | une exécution pour toute une série temporelle |
| `sortie` | `fichier` (défaut) | l'outil nomme et écrit son fichier lui-même |
| | `flux` | l'outil écrit sur la sortie standard ; SimulHub redirige |
| | `argument` | SimulHub calcule le chemin et le passe à l'outil |

`extension_sortie` est **obligatoire** pour `flux` et `argument` (c'est alors
SimulHub qui nomme le fichier) et **refusée** pour `fichier`. Un outil peut
aussi porter `sous_dossier_sortie`, `parallelisable`, et une table
`codes_retour` qui traduit les codes de retour en phrases lisibles (les
enveloppes du projet en publient).

En mode `groupe`, l'ordre des fichiers passés à l'outil définit l'ordre des
**pas de temps** du fichier produit. Le tri se fait sur l'**index numérique**,
jamais sur le texte : un tri lexicographique donnerait `A001, A0010, A002` et
une animation valide, lisible dans ParaView, et fausse. Les séries sont en
outre séparées par `(dossier, nom de base)`, pour que deux calculs d'une même
étude ne soient jamais fondus (invariants I15, I16 ; fonction
`constituer_unites`).

### Conversion des animations : deux outils au choix (version 6)

La phase « Conversion des animations » propose :

- **anim_to_vtkhdf** (défaut, enveloppe Kitware) — `entree = groupe`,
  `sortie = argument`. Convertit toute la série `Axxx` en **un seul** fichier
  `.vtkhdf`, beaucoup plus rapide à lire dans ParaView, avec extraction des
  pièces nommées. L'enveloppe `AnimToVTKHDF.bat` prend un dossier d'entrée, un
  dossier de sortie et un nom de fichier ; elle cherche et trie les `Axxx`
  elle-même. SimulHub n'a donc pas à passer la liste, ce qui écarte tout risque
  de dépasser la longueur maximale d'une ligne de commande Windows.
- **anim_to_vtk** (repli, OpenRADIOSS) — `entree = fichier`, `sortie = flux`.
  VTK legacy ASCII, un fichier par pas de temps, lent à relire. Conservé le
  temps que le convertisseur Kitware soit éprouvé sur les modèles réels, et
  pour les versions de ParaView qui liraient mal le VTKHDF.

Les deux rangent leurs sorties dans des sous-dossiers **différents**
(`resultats/vtkhdf` et `resultats/vtk`) : changer d'outil ne détruit jamais ce
que l'autre a produit. Le cœur refuse d'ailleurs deux outils interchangeables
dont l'un rangerait ses sorties et l'autre non.

**Pas d'option `-n`.** OpenRADIOSS n'enlève jamais un élément supprimé du
fichier d'animation : il le conserve et met son champ `EROSION_STAT` à 0. La
connectivité est donc identique d'un pas de temps à l'autre, ce qui est
précisément le cas que le mode statique (défaut) traite. `-n` ne serait
nécessaire que pour un modèle qui **crée** des éléments en cours de calcul.

### Le choix d'outil est une préférence, pas une règle de pipeline

Quand une phase propose plusieurs outils, l'onglet **Préférences** des réglages
affiche une liste déroulante par phase concernée (construite depuis le `.ini`,
aucun nom de phase codé en dur). Le choix est enregistré dans
`hub_preferences.json` sous `outil_par_phase`, **jamais dans le `.ini`**. C'est
le seul réglage dont une valeur périmée est ignorée en silence : une préférence
désignant un outil retiré du `.ini` retombe sur le défaut, sans bloquer le
démarrage. Le `.ini`, lui, reste la référence et échoue bruyamment s'il est
incohérent.

---

## 6. Concurrence entre études (version 5)

Plusieurs études peuvent travailler en même temps : archiver l'une pendant que
l'autre calcule, ou lancer deux calculs de front.

- **Un seul travail par étude, jamais deux.** Deux traitements sur le même
  dossier s'écraseraient leurs fichiers ; archiver pendant qu'un solveur écrit
  produirait une archive incohérente.
- **Plusieurs études en parallèle**, dans la limite de la préférence
  `etudes_simultanees` (2 par défaut, modifiable). Un calcul, un export, un
  archivage sont tous des « travaux » qui occupent leur étude et comptent dans
  ce plafond.
- Chaque travail a son onglet de sortie, son avancement et son bouton d'arrêt.
  Aucun état de traitement n'est stocké sur la fenêtre : c'est ce qui rend la
  concurrence possible.

Attention : le nombre total de processus est le produit d'`etudes_simultanees`
par `conversions_paralleles`, et le disque reste le facteur limitant. Le
parallélisme est porté par l'**outil** (`parallelisable`) depuis la version 6,
pas par la phase.

### Le mode réduit (version 6.2)

Un calcul OpenRADIOSS dure des heures. Pendant ce temps la grande fenêtre gêne
à l'écran, alors qu'on veut garder l'avancement et le bouton d'arrêt sous les
yeux. Le bouton **Réduire** (Ctrl+M) masque la fenêtre principale et ouvre un
moniteur, une ligne par travail : étude, avancement, temps écoulé, dernière
ligne de sortie, bouton d'arrêt.

```
+-----------------------------------------------+
| SimulHub — suivi                              |
| chute_1m                             1 h 12   |
| Moteur — 1 / 1                    [ Arrêter ] |
| CYCLE 128000  T= 4.9871E-02                   |
| --------------------------------------------- |
| boitier_2m                              3 min |
| Conversion des animations — 42 / 300 [Arrêter]|
|                        [ Revenir à SimulHub ] |
+-----------------------------------------------+
```

Quatre règles décidées ici :

- **Masquer, pas fermer.** `hide()` et non `close()` : fermer poserait la
  question « quitter quand même ? », et un oui de trop tuerait le calcul.
- **Une question restaure d'abord la fenêtre.** Une boîte modale sans la fenêtre
  à laquelle elle se rapporte n'apprend rien, et elle apparaît parfois derrière
  une autre application.
- **Une fin de calcul sans question ne restaure rien.** Une fenêtre qui
  ressurgit seule par-dessus le travail en cours est exactement ce que le mode
  réduit doit éviter. Le compte rendu reste lisible dans le moniteur.
- **Une ligne par travail**, pas un panneau pour un travail unique — sinon le
  moniteur contredirait la concurrence de la version 5.

### Ce que le mode réduit ne fait pas

Il **ne libère pas de ressources**. Une fenêtre Qt inactive ne consomme pas de
CPU, et le solveur sature le disque et les cœurs bien avant que SimulHub ne
pèse. Le gain est l'écran et l'attention, pas la machine.

Le seul poste qui grandissait vraiment pendant un calcul long était la zone de
sortie d'un travail, sans plafond : un moteur de plusieurs heures y accumulait
tout son listing, et rien ne l'en délogeait tant que l'onglet restait ouvert. La
préférence `lignes_max_sortie` (5000 par défaut, 0 = illimité) le borne. Au-delà,
les lignes les plus **anciennes** disparaissent de l'interface — sans conséquence
pour le moteur, qui écrit son `_0001.out` sur le disque, à ne pas oublier pour un
outil dont la sortie ne vit nulle part ailleurs.

**Un calcul ne survit pas à la fermeture de SimulHub.** Le processus reste fils
de SimulHub, comme avant. Le détacher réellement a été écarté : voir les
décisions écartées, section 7.

---

## 7. Décisions prises

| Décision | Raison |
|---|---|
| Modèle positionnel : niveau 1 = projet, niveau 2 = étude | Aucune devinette, donc aucune étude invisible |
| Suppression des ancres | Coût d'erreur asymétrique : une ancre manquante fait disparaître une étude |
| Une étude absorbe ses sous-dossiers | Ranger geometrie/ modele/ calcul/ resultats/ sans éclater l'étude |
| Suppression des variantes ; une étude = un `.pmx` | La définition par nom de base ne tenait pas sur le pipeline réel |
| Pipeline décrit dans le `.ini` (branches, phases) | Le déroulé change plus souvent que le code |
| Branches qui coexistent, ne fusionnent jamais | CalculiX et OpenRADIOSS portent sur la même étude sans se rejoindre |
| Entrées et sorties déclarées séparément | Une phase montre ce qu'on lui donne ET ce qu'elle rend |
| `masquer_en_sortie` | Garder le lien de production sans noyer une phase sous 500 fichiers |
| Boucle d'itération gérée par l'état, pas la structure | Un graphe aurait imposé un affichage de graphe pour un besoin qui tient dans un statut |
| Fichier d'état par étude, dans `_simulhub\` | Le disque ne peut rien dire de la branche CalculiX |
| Trois modules d'écriture aux règles distinctes | actions n'écrase rien, etat réécrit ses métadonnées, reglages édite le `.ini` |
| Aucun écrasement d'un fichier de simulation | Seul endroit où l'utilisateur perdrait du travail. Règle stricte. Exception unique depuis la v6.4 : le starter .rad, depuis la page Modèle (section 2) |
| Écritures atomiques (temporaire puis `os.replace`) | Une coupure ne laisse pas un fichier à moitié écrit |
| Un état/une archive illisible n'est jamais écrasé | Perdre des données en silence est pire que ne rien afficher |
| Édition du `.ini` chirurgicale (jamais configparser) | Préserver les 300 lignes de commentaires du fichier |
| `.ini` rechargé à blanc avant enregistrement | Une valeur fautive ne doit pas empêcher le redémarrage |
| Outils dans `SimulHub\outils\<nom>\`, variable `{outils}` | Installation déplaçable d'un bloc |
| Environnements d'exécution dans le `.ini` | OpenRADIOSS a besoin de RAD_CFG_PATH et d'un PATH étendu, sans droits admin |
| Lancement suivi, en fil séparé | Un solveur tourne des minutes ; la fenêtre ne doit pas figer |
| Un lot s'arrête au premier échec | La même erreur répétée 240 fois noie la sortie |
| Rien enchaîné après un échec | Convertir les sorties d'un calcul interrompu produirait des résultats faux |
| Confirmation d'écrasement transmise à l'outil | Sinon l'utilisateur accepte et l'outil refuse quand même |
| Un travail par étude, plusieurs études en parallèle | Concurrence utile sans corruption de fichiers partagés |
| Archivage-purge vérifié avant toute suppression | Seule opération irréversible : l'archive est relue fichier par fichier d'abord |
| Restauration qui n'écrase jamais | L'archive peut être plus ancienne que ce qui est en place |
| Toute opération fichiers en fil séparé | Compresser des Go figerait la fenêtre |
| Interface sans logique métier, sans écriture directe | Tout passe par les modules dédiés ; vérifiable d'un coup d'œil |
| **(v6) Comportement d'entrée/sortie porté par l'outil, pas la phase** | **Condition pour que deux outils soient interchangeables sous une phase** |
| **(v6) `.ini` d'avant v6 refusé, sans compatibilité arrière** | **Deux endroits possibles pour la même clé rendraient le fichier illisible** |
| **(v6) Une phase peut proposer plusieurs outils (`outils`)** | **VTKHDF et anim_to_vtk font le même travail ; l'un remplace l'autre** |
| **(v6) VTKHDF par défaut, anim_to_vtk en repli** | **Lecture bien plus rapide dans ParaView, fichier unique, pièces nommées** |
| **(v6) Pas d'option `-n` pour le VTKHDF** | **La connectivité ne change pas : les éléments érodés restent, `EROSION_STAT`=0** |
| **(v6) Mode `groupe` trié sur l'index numérique** | **L'ordre définit les pas de temps ; un tri texte produirait une animation fausse** |
| **(v6) Séries séparées par (dossier, base)** | **Deux calculs d'une même étude ne doivent jamais être fondus** |
| **(v6) Table `codes_retour` sur l'outil** | **Les enveloppes publient leurs codes ; un numéro nu ne donne aucune piste** |
| **(v6) Choix d'outil en préférence, repli silencieux sur le défaut** | **Un réglage de confort périmé ne doit pas empêcher le démarrage** |
| **(v6.2) Mode réduit : la fenêtre est masquée, jamais fermée** | **Fermer poserait la question « quitter ? » ; un oui de trop tue un calcul de plusieurs heures** |
| **(v6.2) Toute question restaure la fenêtre avant de s'afficher** | **Une boîte modale sans la fenêtre dont elle parle n'apprend rien** |
| **(v6.2) Une fin de calcul silencieuse ne restaure rien** | **Une fenêtre qui ressurgit seule par-dessus le travail en cours est ce que le mode réduit doit éviter** |
| **(v6.2) Le moniteur n'a pas de parent et n'est pas une fenêtre Qt.Tool** | **Qt masque ces fenêtres avec leur parent : le moniteur disparaîtrait dans son seul cas d'usage** |
| **(v6.2) Plafond de lignes sur la sortie d'un travail** | **Seul poste qui grandissait vraiment pendant un calcul long** |
| **(v6.3, chantier R) Cœur de RadEdit partagé dans `radcoeur/`, RadEdit passe « Legacy »** | **Le pré-traitement de SimulHub (lots 6 et 7) réutilise cartes, matériaux, contacts et l'écriture sûre de `rad_fichier` au lieu de les recopier. Fin de la règle « RadEdit strictement autonome » : il ne marche plus hors de SimulHub. Legacy = lançable, tests verts, plus de nouvelles fonctions (choix de Louis, 2026-12-16 et 2026-12-18)** |
| **(v6.3) Un seul Python pour SimulHub et RadEdit** | **RadEdit ne pouvant plus vivre seul, un second interpréteur ne servait plus à rien. Coût : PySide6 est figé avec pyside6-scintilla (`requirements-bureau.txt`), les deux montent ensemble (choix de Louis, 2026-12-18)** |
| **(v6.4, lot 6a) Le starter .rad se modifie depuis la page Modèle ; original dans `_inp2rad/`** | **Le pré-traitement maison doit pouvoir changer le modèle (choix de Louis, 2026-12-17). Copie de travail au même nom et dans le même dossier, car le starter exige que le nom du fichier suive le nom du calcul de /BEGIN ; l'original à part protège les modifications d'une reconversion forcée (choix de Louis, 2026-12-18)** |
| **(v6.5, lot 6b) Les réglages .rad de SimulHub sont ceux de RadEdit : `rad_config.py` dans `radcoeur/`, `outils/RadEdit/rad_config.ini` seule source** | **Le catalogue des cartes (`cfg_radioss`, chaîne des versions) et les bibliothèques sont les mêmes dans les deux outils ; pas de clés en double dans `hub_config.ini` (choix L6-a de Louis, 2026-12-18). La bibliothèque de matériaux s'édite toujours dans RadEdit Legacy** |

### Décisions écartées

- **Ancres**, **variantes** (par nom, sous-dossier, ou déclarées), **parcours
  unique par étude** : rendues caduques par les décisions ci-dessus.
- **Graphe de pipeline éditable** : l'essentiel du travail partirait dans la
  plomberie d'éditeur.
- **Option `-n` du convertisseur VTKHDF** : inutile ici, la connectivité des
  animations OpenRADIOSS ne change pas d'un pas de temps à l'autre (section 5).
- **Détacher réellement un calcul** (v6.2) : un solveur qui survivrait à la
  fermeture de SimulHub. Écarté, le coût étant sans rapport avec le besoin
  exprimé — dégager l'écran, ce que le mode réduit fait. Il faudrait abandonner
  le tube de sortie (donc réécrire le mode `sortie = flux`, où la sortie
  standard **est** le résultat), un processus superviseur pour l'enchaînement et
  le marquage du statut, un verrou sur disque pour tenir G8 d'une session à
  l'autre avec ses verrous périmés, et un arrêt par PID. À rouvrir seulement
  s'il devient nécessaire de fermer SimulHub pendant un calcul.
- **Deux outils VTKHDF (statique et non-statique)** : envisagé au cas où
  l'érosion changerait la connectivité, écarté après vérification du
  comportement `EROSION_STAT`.
- **Passer la liste des fichiers au convertisseur** : l'enveloppe prend un
  dossier et cherche les `Axxx` elle-même, ce qui évite la limite de longueur
  de ligne de commande Windows.
- **Compression à la volée pour garder les VTK compressés** : ParaView ne lit
  pas un `.zip`, et un VTK n'est jamais consulté seul mais en série ; il faudrait
  tout extraire au moment de voir le résultat. Le VTKHDF, fichier unique, règle
  en partie ce point ; le `.vtu` compressé reste à étudier (meshio + numpy).
- **Outil externe type 7-Zip** : `zipfile` de la bibliothèque standard suffit.
- **Statuts déclarés dans le `.ini`** : ils portent du comportement, pas
  seulement un libellé.

---

## 8. Architecture

```
hub_config.ini      racines, pipeline, classement, outils, environnements
      |
hub_core.py         modèle, lecture du disque, classement, pipeline
      |             n'écrit rien, ne lance rien, pas de Qt
      |
      +--> hub_actions.py    dossiers, import, export, archivage/purge,
      |                      restauration. N'écrase jamais un fichier de simu
      +--> hub_etat.py       avancement déclaré, sous <etude>\_simulhub\
      +--> hub_reglages.py   préférences (JSON) + édition ciblée du .ini
      +--> hub_outils.py     lancement des processus, suivi, environnements
      +--> hub_gui.py        interface PySide6, aucune logique métier
             |
             +--> hub_moniteur.py   fenêtre de suivi du mode réduit
```

`hub_moniteur.py` est une **feuille** de l'architecture : il n'importe rien de
SimulHub, pas même `hub_core`. Il reçoit des `EtatTravail` — de simples données
— et renvoie deux intentions par signaux (« arrêter ce travail », « revenir »).
C'est ce qui le rend testable seul, en plateforme `offscreen`, sans
configuration ni disque, et ce qui écarte l'import circulaire avec `hub_gui`.

### Versions des fichiers

| fichier | version |
|---|---|
| `hub_config.ini` | 4.1 |
| `hub_core.py` | 4.1 |
| `hub_gui.py` | **5.3** |
| `hub_moniteur.py` | **1.0** |
| `hub_outils.py` | 3.2 |
| `hub_actions.py` | 2.6 |
| `hub_etat.py` | 1.1 |
| `hub_reglages.py` | **1.6** |
| `test_hub_core.py` | 4.1 |
| `test_hub_actions.py` | 2.2 |
| `test_hub_etat.py` | 1.1 |
| `test_hub_outils.py` | 1.2 |
| `test_hub_moniteur.py` | **1.0** |
| `test_hub_reglages.py` | **1.3** |
| `outils/inp2rad/lancer_inp2rad.py` | 1.0 |
| `pytest.ini` | 1.0 |

*Le numéro de « version 6 » désigne le jalon du projet ; les fichiers ont leur
propre versionnage. Les fichiers touchés par la version 6 sont `hub_config.ini`,
`hub_core.py`, `hub_outils.py`, `hub_gui.py`, `hub_reglages.py` et leurs tests.
La version 6.1 touche `hub_core.py`, `hub_reglages.py`, `hub_gui.py`,
`hub_config.ini`, `test_hub_core.py` et `test_hub_reglages.py`.
La version 6.2 touche `hub_gui.py`, `hub_reglages.py`, `test_hub_reglages.py`,
et ajoute `hub_moniteur.py` et `test_hub_moniteur.py`.*

---

## 9. Conventions de code

- Français partout : code, commentaires, messages, noms de fonctions.
- En-tête « CONTEXTE POUR REPRISE DU CODE » en tête de chaque module, avec rôle,
  place dans l'architecture, numéro de version et invariants numérotés.
- Invariants en vigueur, par module :
  - **I1 à I17** — cœur (`hub_core.py`) ; I15 et I16 sont propres à la version 6
    (comportement d'entrée/sortie sur l'outil ; tri numérique du mode groupe),
    I17 à la version 6.1 (variables de chemin, texte brut des racines conservé)
  - **A1 à A8** — écriture disque (`hub_actions.py`)
  - **E1 à E6** — état déclaré (`hub_etat.py`)
  - **O1 à O7** — lancement de processus (`hub_outils.py`) ; O7 est propre à la
    version 6 (le module ne décide ni du découpage ni du nom de sortie)
  - **R1 à R8** — réglages (`hub_reglages.py`) ; R8 est propre à la version 6.1
    (la lecture rend le texte du fichier, jamais une valeur interprétée)
  - **G1 à G21** — interface (`hub_gui.py`) ; G18 est propre à la version 6.1
    (la boîte de réglages affiche le texte du `.ini`, pas la valeur résolue),
    G19 à G21 à la version 6.2 (mode réduit, restauration avant toute question,
    plafond de lignes de sortie)
  - **M1 à M6** — moniteur réduit (`hub_moniteur.py`), version 6.2
- Exceptions dérivant toutes de `ErreurSimulHub`.
- Tests par module, chacun construisant sa propre arborescence temporaire, sans
  dépendance à l'ordre ni au disque de la machine.
- `pytest.ini` limite la collecte aux `test_hub_*.py` de la racine, sinon pytest
  descend dans `WPy64-*\` et `outils\`. **Un nouveau fichier de tests doit
  s'appeler `test_hub_<sujet>.py`.**
- `test_hub_moniteur.py` est le premier fichier de tests qui construit des
  widgets. Deux précautions à reprendre si d'autres morceaux de l'interface
  deviennent testables : poser `QT_QPA_PLATFORM=offscreen` **avant** l'import de
  PySide6, et n'ouvrir qu'une seule `QApplication` par session pytest. Le
  fichier se saute entièrement si PySide6 n'est pas installé, pour que le cœur
  reste testable sans interface.
- Toute fonction ajoutée vient avec au moins un test, y compris un cas limite.

---

## 10. État d'avancement

**Fait.**

- Cœur : modèle positionnel, pipeline (branches, phases, entrées/sorties),
  environnements d'exécution, outils interchangeables et modes entrée/sortie
  (v6), découpage en unités avec tri numérique (v6).
- Interface : arbre projet->étude filtrable, vue processus à deux zones par
  phase, statuts déclarés, lancement suivi en lot et en parallèle, concurrence
  entre études, menu Fenêtre, réglages (dont choix d'outil par phase),
  export/archivage/restauration, poids des études, titres de phase repliables.
- Modules d'écriture : actions, état, réglages, tous atomiques et prudents.
- Outils raccordés : PrePoMax, ParaView, éditeur, tableur, inp2rad (via
  enveloppe), starter/moteur/th_to_csv OpenRADIOSS, conversion des animations en
  VTKHDF (Kitware) ou VTK legacy.
- Mode réduit (v6.2) : moniteur de suivi, plafond de lignes de sortie,
  restauration automatique avant toute question.
- **212 tests** (cœur, actions, outils, réglages, état, moniteur).

**À vérifier sur l'installation réelle (voir section 12).**

**Pistes futures** : statut de fraîcheur (comparer dates entrée/sortie), ouvrir
le `.vtkhdf` dans ParaView avec le seuillage `EROSION_STAT` déjà posé (état
`.pvsm` ou script au lancement), bibliothèque de cartes matériaux RADIOSS,
format `.vtu` compressé.

---

## 11. Limites connues

- **Les chemins OpenRADIOSS et VTKHDF doivent être réels pour que les commandes
  marchent.** Ils sont indicatifs dans le `.ini` livré. Le convertisseur VTKHDF
  (`animtovtkhdf`) doit être installé dans le WinPython de SimulHub, et son
  `config.bat` pointé sur ce même `python.exe`.
- **Lancement d'un `.bat` sans shell — à confirmer.** La commande VTKHDF appelle
  `AnimToVTKHDF.bat` directement (invariant O1, `shell=False`). Si le lancement
  échoue avec une erreur système au lieu d'un code de retour, la ligne de repli
  `cmd.exe /c "..."` est commentée juste au-dessus de la commande dans le
  `.ini` ; on y perd le contrôle d'existence du `.bat` avant lancement (O3).
- **Onglet Réglages du choix d'outil peu éprouvé.** La liste déroulante par
  phase compile mais n'a pas encore été exercée sur poste réel.
- **Compteur de progression inutile en mode groupe.** Le VTKHDF fait une seule
  exécution longue au lieu de N courtes : la barre `0 / N` ne bouge pas, seule
  la sortie texte de l'outil renseigne.
- **`QTreeWidget` plutôt que `QAbstractItemModel`** : si un jour il faut trier
  par colonnes ou afficher des milliers de lignes, le panneau gauche sera à
  réécrire.
- **Le mode réduit ne libère aucune ressource** : une fenêtre masquée ne
  consommait déjà presque rien. Seul le plafond de lignes change quelque chose
  de mesurable, et le solveur reste le seul poste qui compte.
- **Le plafond de lignes coupe le DEBUT du listing dans l'interface.** Pour le
  moteur c'est sans conséquence (`_0001.out` est sur le disque) ; pour un outil
  dont la sortie n'est écrite nulle part ailleurs, la préférence est à passer à
  0. Le nouveau plafond ne s'applique qu'aux travaux ouverts après le
  changement : tronquer une sortie en cours de lecture serait pire.
- **Un calcul ne survit pas à la fermeture de SimulHub** : le mode réduit masque
  la fenêtre, il ne détache rien (section 7, décisions écartées).
- **`setQuitOnLastWindowClosed(False)`** est indispensable au mode réduit, sans
  quoi masquer la fenêtre principale ferait quitter Qt et emporterait les
  calculs. La contrepartie est que la sortie doit être explicite :
  `closeEvent` appelle `QApplication.quit()`. Un futur point d'entrée qui
  ouvrirait une fenêtre sans passer par `FenetreSimulHub` devra y penser, sinon
  le processus resterait vivant et invisible.
- **`hub_gui.py` dépasse 2600 lignes.** Les modifications en masse par recherche
  de texte y sont risquées. À découper : la boîte de réglages et les classes de
  tâches peuvent partir dans leurs propres modules.
- **Le `.ini` livré n'est couvert par aucun test** : casser l'ordre des règles
  dans le vrai fichier ne fait échouer personne.
- **Archivage-purge** : seule opération irréversible. Jamais automatique, jamais
  enchaînée, bouton par défaut « Non », archive relue fichier par fichier avant
  toute suppression (A7). Une étude entièrement archivée ne tient plus que dans
  un `.zip` : ce n'est pas une sauvegarde, une copie ailleurs reste nécessaire.
- **Restauration non annulable** : une extraction coupée laisserait des fichiers
  à moitié restaurés, bloqués ensuite par la règle de non-écrasement.
- **Concurrence limitée par le disque** : deux conversions sur deux études iront
  souvent moins vite que l'une après l'autre. Le débit d'écriture est le facteur
  limitant, pas le CPU.
- Un projet ne peut pas avoir de sous-dossier ordinaire.
- Classement par nom uniquement, jamais par contenu.
- Côté CalculiX, rien ne peut contredire une déclaration fausse.

---

## 12. Questions ouvertes

- **Lancement de `AnimToVTKHDF.bat` sans shell** (voir section 11) : à valider
  au premier essai.
- **Le convertisseur VTKHDF a-t-il besoin d'un environnement ?** Déclaré sans
  `environnement = openradioss`, au motif qu'il lit les animations directement.
  À confirmer.
- **Nom des champs dans le VTKHDF** : vérifier que `EROSION_STAT` ressort sous
  ce nom après conversion Kitware, sinon le seuillage ParaView sera à refaire
  une fois.
- **Chemins et exécutables OpenRADIOSS réels**, et liste exacte des variables
  d'environnement. Le mode SMP (`engine_win64.exe`) est retenu ; `OMP_NUM_THREADS`
  est à ajuster au nombre de cœurs physiques.
- **`th_to_csv`** : il a `sous_dossier_sortie = resultats/csv` avec
  `sortie = fichier`, donc on l'exécute dans le dossier cible. Si l'outil écrit
  à côté de son entrée, cette ligne est à retirer. À vérifier sur un vrai `Txx`.
- **Formats d'import PrePoMax** à confirmer : OBJ, `.unv`, `.vol`, `.msh` non
  confirmés. Le `.ini` est optimiste, retirer ce que PrePoMax n'ouvre pas.
- **Où PrePoMax écrit ses fichiers de travail CalculiX** (dossier temporaire ?),
  pour décider s'il faut l'ajouter à `dossiers_ignores`.
- **PrePoMax `-w`** : testé, ne change pas le dossier proposé à l'enregistrement.
  À reprendre si une autre option existe.
- **Gain réel du parallélisme de conversion** : à mesurer, le disque limite.
- **Faut-il un historique des exécutions** dans le fichier d'état ?
