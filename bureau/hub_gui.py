# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_gui.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 7.4 (2026-12-25 : courbes converties rangées après conversion, sortie « voisin ») ;
          7.3 (2026-12-24 : scan automatique des études, G38) ;
          7.2 (2026-12-19 : règle du .inp du mailleur posée sur la page Modèle, G37) ;
          7.1 (2026-12-19 : fichier modèle SimulHub de la page Modèle, règle du .ini
          posée sur la page, onglets CAO modifiés consultés avant de quitter, G37) ;
          7.0 (2026-12-17 : refonte RF3 — courbes de la Vue 3D ouvertes dans la
          page Courbes, G36) ;
          6.9 (2026-12-17 : refonte RF1 — rail rangé Pré / Calcul / Post,
          Journal en bas près des Réglages, barre d'étude au-dessus des pages,
          onglets des pages Modèle et Vue 3D rangés par étude, G35) ;
          6.8 (2026-12-17 : page « Modèle » (pré-traitement) séparée de la Vue 3D
          des résultats, G34) ;
          6.7 (2026-12-17 : mises à jour — fermeture pour maj_simulhub.py, compte rendu et recherche au démarrage, G33) ;
          6.6 (2026-12-17 : version globale dans le titre, avertissements du fichier local au journal, I22) ;
          6.5 (2026-12-17 : import de hub_langue manquant, SimulHub ne démarrait plus) ;
          6.4 (2026-12-16 : interface traduisible, G29 ; langue installée au démarrage) ; 6.3 (2026-12-16 : page Vue 3D, G28 ; G16 : cinq pages) ; 6.2 (2026-12-14 : rangé dans bureau/, imports « from coeur import … ») ; avant : 6.1
================================================================================

ROLE DU MODULE
--------------
Fenêtre principale de SimulHub (PySide6). Depuis la version 6.0 (SimulHub 7.0,
piste D des maquettes) :

    ┌────┬──────────────┬───────────────────────────────────────────────┐
    │ SH │ Études  ⟳ ⊞ +│ SIR-X / SIR-XT01_Recale1          ✎ ⇩ 📁 zip ⋯│
    │    │ [filtre]     │ 214 fichiers · 18,6 Go · 6 faites sur 11       │
    │Étu.│ SIR-X        │ ┌ Pipeline ─────────────── carte ───────────┐  │
    │Calc│  XT01   6/11 │ └───────────────────────────────────────────┘  │
    │Cour│  ▬▬▬▬▭▭      │ ┌ Prochaine étape : détail de la phase ─────┐  │
    │Jour│  Prochaine : │ └───────────────────────────────────────────┘  │
    │    │              │ ● 308-30deg · Moteur — 41 / 120     [Voir]     │
    │Réd.│              │                                                │
    │Rég.│              │                                                │
    └────┴──────────────┴───────────────────────────────────────────────┘

Un RAIL à gauche (Études, Calculs, Courbes, Journal ; Réduire, Réglages) et
quatre PAGES : Études (liste des études et vue de l'étude), Calculs (un onglet
de sortie par travail), Courbes (depuis la 6.1 : un sous-onglet par tracé de
l'assistant de courbes), Journal (anomalies du dernier scan). Ce module garde
la fenêtre, la navigation, les travaux en tâche de fond, le mode réduit et
tous les GESTES (statut, notes, lancement, archivage, export…). Ce que montre
la page Études est construit par hub_gui_etude ; la boîte de réglages vit dans
hub_gui_reglages ; la carte du pipeline dans hub_carte.

Faits observés (fichiers, hub_core) et faits déclarés (statuts, hub_etat)
restent distincts à l'écran, et leur désaccord est affiché (G5).

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_config.ini
          |
    hub_core.py     lecture du disque, classement, pipeline — n'écrit rien
          |
          +-- hub_actions.py   créer projet / étude, importer (n'écrase jamais)
          +-- hub_etat.py      avancement déclaré et commentaires, sous
          |                    <etude>/_simulhub/
          +-- hub_outils.py    lancement des applications externes
          |
    hub_gui.py      CE MODULE : fenêtre, navigation, travaux, gestes
          |
          +-- hub_gui_etude.py    page Études : vue d'étude, détail de phase,
          |                       liste des études, bandeau des calculs
          +-- hub_gui_reglages.py boîte de réglages
          +-- hub_carte.py        carte du pipeline (feuille)
          +-- hub_moniteur.py     fenêtre de suivi du mode réduit (feuille)
          +-- hub_notes.py        boîte des commentaires (feuille)
          +-- hub_theme.py        apparence (feuille)

INVARIANTS DE L'INTERFACE
-------------------------
  G1  Aucune logique métier ici. L'interface ne décide jamais qu'un dossier est
      une étude, qu'un fichier relève d'une phase, ni ce qui est en aval de
      quoi. Elle appelle hub_core / hub_etat et affiche le résultat. Si une
      règle manque, elle va dans le .ini ou dans le cœur, jamais ici.
  G2  L'interface n'écrit jamais directement sur le disque. Toute création
      passe par hub_actions, toute écriture d'état par hub_etat, tout
      lancement par hub_outils. Aucun `open()`, `mkdir()` ou `copy()` dans ce
      fichier.
  G3  Toute ErreurSimulHub est attrapée et présentée dans une boîte de
      dialogue lisible. L'utilisateur ne doit jamais voir une trace Python.
  G4  La sélection est mémorisée par CHEMIN et restaurée après un rescan. Sans
      cela, créer une étude ou importer un fichier renvoie l'utilisateur en
      haut de l'arbre à chaque action.
  G5  Faits observés et faits déclarés restent distincts à l'écran. Le nombre
      de fichiers vient du disque, le statut vient de l'utilisateur, et les
      incohérences sont signalées au lieu d'être corrigées.
  G22 (VERSION 5.4) Un commentaire n'est JAMAIS écrit sans un geste explicite
      de l'utilisateur et un texte qu'il a saisi. Aucun commentaire
      automatique, ni en fin de calcul, ni lors d'un enchaînement : un
      historique rempli par la machine noierait les notes utiles, qui sont la
      seule raison d'être de cet historique.
  G23 (VERSION 5.4) Avant d'ajouter un commentaire, l'état de l'étude est
      RELU sur le disque. `etat_courant` date de l'affichage de l'étude ; une
      fin de calcul, ou SimulHub ouvert sur une autre machine sur le même
      disque, a pu réécrire le fichier entre-temps. Ecrire depuis la copie
      en mémoire effacerait ces changements sans le dire.
      Exception assumée : le passage à « à refaire » par la liste déroulante
      repart de `etat_courant`, comme tout changement de statut depuis la
      version 1.0 ; le statut et son commentaire sont écrits ensemble.
  G25 (VERSION 5.6) APPARENCE : ce module ne contient AUCUNE couleur (H1
      de hub_theme, vérifié par test_hub_theme). Il pose des RÔLES sur ses
      widgets (« secondaire », « encadre » + « niveau », « pastille » +
      « statut », « console »…) et ses icônes passent par
      hub_theme.poser_icone, qui sait les repeindre au changement de thème.
      Après un changement de propriété À CHAUD (statut d'une pastille), il
      faut appeler hub_theme.repolir, sinon l'écran ne suit pas.
  G26 (VERSION 5.6) Tout bouton ou action qui ne montre QU'UNE ICONE porte
      une description au survol (setToolTip) qui dit ce que fait le geste,
      et ce qu'il ne fait pas quand c'est utile (« n'écrase jamais… »). Les
      actions qui lancent un traitement gardent leur libellé à côté de
      l'icône : une icône seule sur un bouton qui démarre un calcul laisse
      trop de place au doute. Vérifié par test_hub_gui.
  G24 (RÉÉCRIT EN 6.1) L'ASSISTANT DE COURBES (hub_gui_courbes) vit dans la
      page Courbes, UN SOUS-ONGLET PAR TRACÉ (choix de Louis, 2026-11-21), et
      non plus dans des fenêtres séparées. Il est importé PARESSEUSEMENT, à
      l'ouverture du premier tracé : SimulHub doit démarrer et fonctionner
      sans numpy, matplotlib ni openpyxl (la page s'affiche, vide). Chaque
      assistant est rendu « intégré » (W5 : integrer()). Un même modèle
      n'est jamais ouvert dans deux onglets. Fermer un onglet ou quitter
      passe par le closeEvent de l'assistant (proposition d'enregistrer). Un
      outil marqué `interne = courbes` dans le .ini (I19) s'ouvre dans cette
      page au lieu de lancer sa commande. Décider qu'un fichier « se trace »
      ou est un modèle appartient à hub_courbes, pas à l'interface (G1).
      Conséquence assumée : en mode réduit, les tracés sont masqués avec la
      fenêtre principale (ils restaient visibles quand c'étaient des
      fenêtres à part).
  G19 (VERSION 5.3) Le MODE REDUIT masque la fenêtre principale, il ne la
      ferme pas. `hide()` et non `close()` : fermer déclencherait closeEvent,
      donc la question « quitter quand même ? », et un OUI de trop tuerait un
      calcul de plusieurs heures. Aucun fil n'est touché en entrant ou en
      sortant du mode : les travaux continuent exactement comme avant.
  G20 (VERSION 5.3) Toute question posée à l'utilisateur RESTAURE d'abord la
      fenêtre principale. En mode réduit, une boîte modale parentée à une
      fenêtre masquée apparaît sans contexte, parfois derrière une autre
      application : l'utilisateur ne sait plus à quoi il répond. En revanche,
      une fin de calcul qui n'appelle aucune question NE restaure rien — une
      fenêtre qui ressurgit seule par-dessus le travail en cours est
      exactement ce que le mode réduit doit éviter.
  G21 (VERSION 5.3) La zone de sortie d'un travail est PLAFONNEE en nombre de
      lignes (préférence « lignes_max_sortie »). Un moteur qui tourne des
      heures accumulait sans limite tout son listing en mémoire, et rien ne
      l'en délogeait tant que son onglet restait ouvert. Le début du listing
      est donc perdu côté interface : c'est acceptable pour les outils qui
      écrivent leur propre listing sur le disque (le moteur et son _0001.out),
      à ne pas oublier pour les autres.
  G18 (VERSION 5.2) La boîte de réglages affiche le TEXTE DU .INI, jamais la
      valeur résolue par le cœur. « {outils}\\\\OpenRADIOSS » doit rester
      « {outils}\\\\OpenRADIOSS » à l'écran : afficher le chemin résolu le
      réécrirait tel quel à l'enregistrement et figerait la lettre du disque
      du jour (voir I17 dans hub_core et R8 dans hub_reglages).
  G16 (RÉÉCRIT EN 6.0) Navigation par le RAIL : quatre pages depuis la 6.1
      (Études, Calculs, Courbes, Journal), cinq depuis la 6.3 (Vue 3D, G28,
      affichée sous Courbes mais 5e dans la pile), un bouton coché par page,
      raccourcis Ctrl+1 à Ctrl+5 (Ctrl+K mène aussi à Courbes). Six depuis
      la 6.8 (Modèle, G34, affichée sous Études mais 6e dans la pile,
      Ctrl+6). Depuis la 6.9 (refonte RF1), le rail est RANGÉ par usage :
      Études, puis « PRÉ » (Modèle), « CALCUL » (Calculs), « POST » (Vue 3D,
      Courbes) ; Journal, qui sert peu, est en bas près de Réduire et
      Réglages (choix de Louis). L'ordre de la pile et les raccourcis ne
      changent pas. Rien ne change de page dans le dos de l'utilisateur : lancer un
      calcul NE bascule PAS sur la page Calculs (le bandeau de la page Études
      et le compteur « Calculs · n » du rail le montrent) ; seul « Voir la
      sortie » y mène. Il n'y a plus ni barre d'outils ni menu : chaque
      raccourci est une QAction de la fenêtre, rappelée dans la description
      au survol du bouton correspondant. Les préférences « panneaux_masques »,
      « phases_repliees », « replier_phases_vides » et « journal_si_anomalies »
      ne servent plus (elles restent lisibles dans le fichier, sans effet).
  G17 (VERSION 4.2) AUCUNE opération sur les fichiers ne s'exécute dans le fil
      de l'interface. Compresser, extraire ou parcourir plusieurs gigaoctets
      prend des minutes ; fait sur place, cela fige la fenêtre entière, qui
      paraît alors plantée. Export, archivage et restauration passent donc tous
      par TacheFichiers. Pendant ce temps la fenêtre reste utilisable, mais les
      actions qui toucheraient aux mêmes fichiers sont refusées (voir occupe).
  G15 (VERSION 4.0) Une étude dont des fichiers ont été archivés le SIGNALE
      dans son en-tête, avec le moyen de les restaurer. Sans cela, une étude
      mise de côté ressemblerait à une étude ratée : peu de fichiers, phases
      vides, sans explication.
  G14 (VERSION 3.9) La purge est la SEULE action irréversible de l'interface.
      Elle n'est jamais automatique, jamais enchaînée, jamais proposée en fin
      de calcul. Elle ne porte que sur des fichiers dont la sortie convertie a
      été retrouvée SUR LE DISQUE, un par un, et la confirmation montre le
      nombre, le poids et l'emplacement de l'archive avant toute suppression.
  G13 (VERSION 3.6) Une confirmation d'écrasement obtenue de l'utilisateur est
      TRANSMISE à l'outil, via son `option_ecrasement`. Certains outils
      protègent eux-mêmes leurs sorties ; sans cette transmission, l'interface
      demandait, l'utilisateur acceptait, et l'outil refusait quand même.
  G11 (VERSION 3.4) Rien n'est enchaîné après un échec ou une interruption.
      Convertir les sorties d'un calcul qui ne s'est pas terminé produirait des
      résultats faux sans le dire, ce qui est le pire des cas.
  G12 (VERSION 3.4) L'interface n'écrit jamais le .ini elle-même : elle passe
      par hub_reglages, qui vérifie que le fichier modifié se recharge avant de
      l'enregistrer (R4). Une boîte de dialogue ne doit pas pouvoir empêcher
      SimulHub de redémarrer.
  G10 (VERSION 3.3) Un lot s'arrête au PREMIER échec. Sur 240 conversions, la
      même erreur répétée 240 fois ne dit rien de plus que la première et rend
      la sortie illisible. L'utilisateur corrige, puis relance : les fichiers
      déjà convertis feront partie de l'avertissement d'écrasement.
  G8  (REECRIT EN 5.0) UN SEUL TRAVAIL PAR ETUDE, jamais deux. Deux calculs
      dans le même dossier s'écrasent mutuellement leurs sorties, et archiver
      une étude pendant que son propre solveur écrit produit une archive
      incohérente : ce sont des corruptions silencieuses.
      En revanche PLUSIEURS ETUDES travaillent de front, dans la limite de la
      préférence « etudes_simultanees ». Chaque travail a son onglet de sortie,
      son avancement et son bouton d'arrêt ; aucun état de traitement n'est
      plus stocké sur la fenêtre, ce qui est précisément ce qui interdisait
      d'en avoir deux avant la version 5.0.
      Les lignes des processus parallèles d'un même travail restent préfixées
      du numéro global du fichier traité.
  G9  (VERSION 3.2) Le lancement d'un outil se fait TOUJOURS dans un fil
      d'exécution séparé. hub_outils.lancer_et_suivre est bloquante ; l'appeler
      directement figerait la fenêtre pendant toute la durée d'un calcul.
  G7  (VERSION 3.1) Chaque phase montre DEUX zones distinctes : ce qu'elle
      consomme et ce qu'elle produit. Elles ne sont jamais fusionnées, même
      quand l'une est vide, sans quoi on ne peut plus lire si un fichier est
      attendu ou déjà obtenu. (6.0 : dans le détail de phase, V4 de
      hub_gui_etude.)
  G6  Une série de fichiers plus longue que `seuil_repli` (dans le .ini) est
      affichée repliée, et sa liste n'est construite qu'au premier dépliage.
      Une étude peut contenir plusieurs centaines d'animations.
  G27 (VERSION 6.0) Après un changement d'état (statut, commentaire, aval à
      refaire, fin de travail), la vue de l'étude est RECONSTRUITE à partir de
      l'état relu, et la ligne de l'étude dans la liste mise à jour, sans
      rescanner le disque. La phase regardée est conservée (V6). Quand le
      geste vient d'un widget de la vue elle-même (la puce de statut), la
      reconstruction est différée au tour suivant de la boucle d'événements :
      détruire un widget pendant qu'il traite son propre clic est une cause
      classique de plantage.
  G28 (VERSION 6.3) La VUE 3D (hub_gui_vue3d) est la 5e page du rail, un
      sous-onglet par fichier .vtkhdf (choix de Louis, 2026-12-16). La page
      est construite au démarrage SANS VTK : hub_gui_vue3d n'importe VTK
      qu'à l'ouverture d'un fichier (U2), SimulHub démarre donc sans VTK. Un
      outil marqué `interne = vue3d` (I19) s'ouvre dans cette page au lieu
      de lancer sa commande. Quitter ferme les vues APRÈS les questions de
      fermeture (rien à enregistrer : une réponse « non » ne doit pas avoir
      fermé les vues pour rien).
  G29 (VERSION 6.4) INTERFACE TRADUISIBLE (chantier de traduction, gettext).
      Tout texte affiché passe par tr() de coeur/hub_langue, écrit EN
      FRANÇAIS et en littéral (LG8) ; jamais de f-string dans tr(), mais
      tr("… {nom} …").format(nom=…). La langue (préférence « langue ») est
      installée dans principal() AVANT toute fenêtre ; un changement dans
      les réglages s'applique donc au redémarrage. Aucun tr() ne doit
      s'exécuter à l'IMPORT d'un module (constante, valeur par défaut d'un
      argument) : il tournerait avant l'installation et resterait en
      français. Une constante est marquée par marquer() et traduite à
      l'affichage (vérifié par test_hub_langue). Les valeurs enregistrées
      (statuts, clés, noms de phases et de dossiers) ne sont jamais
      traduites (LG4) ; les libellés de statut passent par
      hub_etat.libelle_statut. Les libellés venus du .ini (phases, outils,
      branches) restent tels qu'écrits dans le fichier.

CHANGEMENT DE LA VERSION 6.1 (SimulHub 7.1)
-------------------------------------------
L'assistant de courbes devient la page « Courbes » du rail, avec un
sous-onglet par tracé (G24 réécrit) ; boutons « Nouveau tracé » et « Ouvrir un
modèle… » dans la page ; double-clic sur un .courbes.json ou « Ouvrir avec…
Assistant de courbes » l'ouvrent dans la page (outil interne, I19 du cœur).

CHANGEMENT DE LA VERSION 6.0 (SimulHub 7.0)
-------------------------------------------
Nouvelle disposition (piste D) : rail et pages (G16 réécrit), liste des études
avec avancement (hub_etat.resume) et prochaine étape (hub_etat.prochaine_phase),
carte du pipeline (hub_carte) et détail de la phase choisie, bandeau des
calculs en cours, branche principale choisie dans les préférences (I18).
Découpage : la boîte de réglages part dans hub_gui_reglages, l'affichage de la
page Études dans hub_gui_etude (Pastille, ZoneFichiers et LigneDePhase
disparaissent d'ici ; format_taille et apercu_note y sont réexportés).
Nouvelle méthode publique `choisir_outil` (menu « changer d'outil » du détail
de phase, même préférence que les réglages).

CHANGEMENT DE LA VERSION 5.6 (livraison 6.10)
---------------------------------------------
Thème clair / sombre / comme Windows (préférence « theme », appliquée tout de
suite depuis les réglages), icônes Lucide avec descriptions au survol, logo
SimulHub.ico en icône de fenêtre. La DISPOSITION est inchangée : elle sera
refaite en 7.0 (piste D des maquettes : rail, liste avec avancement, carte du
pipeline). Les couleurs de statut et d'encadré sont passées dans hub_theme ;
_encadre prend désormais un NIVEAU (« info », « alerte », « erreur ») au lieu
d'une couleur.

LIMITES CONNUES DE CETTE VERSION
--------------------------------
1. Le scan DEMANDÉ (démarrage, F5, après une action) est SYNCHRONE : la
   fenêtre se fige pendant le parcours. Peu sensible sur SSD local. Le scan
   automatique, lui, se fait dans un fil séparé (G38).
2. Les phases qui déclarent un outil dans le .ini ne le lancent que sur UN
   fichier d'entrée. Une phase qui en a plusieurs — la conversion des
   animations, avec ses centaines de fichiers — n'affiche pas encore de bouton.
   Le traitement en lot est le chantier suivant ; toute la mécanique
   (environnement, suivi, redirection) est en place pour lui.
3. QTreeWidget et widgets construits à la main plutôt qu'un
   QAbstractItemModel. Choix assumé : moitié moins de code pour ce volume. Si
   un jour il faut trier par colonnes ou afficher des milliers de lignes, le
   panneau sera à réécrire, pas à ajuster.
4. Le rescan complet après chaque action est brutal mais sûr : il garantit que
   l'affichage correspond au disque. Sur des racines très grandes, il faudra
   ne recharger que le projet touché.
5. (VERSION 6.0) La liste des études lit le fichier d'état de CHAQUE étude à
   chaque scan, pour son avancement et sa prochaine étape (c'était la raison
   de l'ancienne limite n° 5). Ce sont de petits fichiers JSON ; sur une
   racine de plusieurs centaines d'études, à mesurer.
6. (VERSION 6.0) La vue d'une étude est reconstruite entièrement après chaque
   changement d'état (G27) : les listes de fichiers dépliées à la main se
   replient. Accepté pour la simplicité ; une mise à jour partielle serait
   possible si cela gêne.

LANCEMENT
---------
    Lancer_SimulHub.bat
ou, depuis le dossier du projet :
    WPy64-313130\\\\python\\\\pythonw.exe hub_gui.py
  G33 (6.7) MISE À JOUR. La fenêtre ne remplace jamais un fichier de
      SimulHub : quitter_pour_maj mémorise les arguments de maj_simulhub.py
      et ferme la fenêtre par le chemin ordinaire (closeEvent : confirmations,
      traitements en cours). principal() ne lance le processus qu'APRÈS la
      fin de la boucle Qt ; si la fermeture est refusée, rien n'est lancé. Au
      démarrage, le compte rendu de la dernière application (_maj/
      resultat.json) est montré une fois, et la recherche d'une nouvelle
      version, si la préférence le demande, se fait en tâche de fond et
      n'affiche rien en cas d'échec.
  G34 (6.8) PRÉ ET POST-TRAITEMENT SÉPARÉS (demande de Louis, 2026-12-17).
      La page « Modèle » (hub_gui_modele.PageModele) reçoit les .rad et .inp,
      la page « Vue 3D » les résultats ; chacune refuse les fichiers de
      l'autre. L'outil interne « vue3d » (I19) aiguille selon l'extension
      (est_modele de hub_gui_vue3d) : « Ouvrir avec… > Vue 3D SimulHub » sur
      un starter mène donc à la page Modèle. Rail : Modèle sous Études (ordre
      du travail), 6e dans la pile, Ctrl+6. Comme G28 : construite sans VTK,
      onglets fermés après les questions de fermeture.
  G35 (6.9) CONTEXTE DE L'ÉTUDE SUR LES PAGES DE TRAVAIL (refonte RF1).
      a. Une barre d'étude (hub_gui_contexte.BarreEtude) est posée au-dessus
         des pages Modèle, Calculs, Courbes et Vue 3D ; elle est masquée sur
         Études (qui montre déjà l'étude) et Journal. Elle montre « Projet ›
         Étude ▾ » (changer d'étude dans le projet), la ligne de suivi de la
         liste, et les fichiers de l'étude utiles à la page, choisis par la
         clé `page` des étapes du .ini (I24). Page Calculs : un bouton vers
         le traitement de l'étude.
      b. Changer d'étude FERME les sous-onglets des pages Modèle et Vue 3D
         qui appartiennent à une AUTRE étude (CX4 de hub_gui_contexte) et les
         retient ; revenir sur une étude rouvre les siens (demande de Louis,
         2026-12-17). Retenu en mémoire seulement (CX3). Sélectionner un
         projet, rafraîchir (F5) ou resélectionner la même étude ne ferme
         rien. La page Courbes n'est pas concernée (lot RF3).
      c. Modèle (modélisation) et Vue 3D (analyse) restent deux pages
         distinctes (G34) : la barre est commune, pas leur contenu.
  G37 (7.1) FICHIER MODÈLE SIMULHUB (chantier mailleur, lot M2) : à chaque
      chargement de la configuration, `_poser_regles_modele` déclare
      l'extension du fichier modèle (declarer_extension_modele) et pose sur la
      page Modèle la règle de son emplacement (chemin_modele_simulhub, I25),
      (7.2) et celle du .inp du mailleur (chemin_maillage_simulhub).
      Quitter consulte d'abord les onglets CAO modifiés (U25).
  G38 (7.3) SCAN AUTOMATIQUE (demande de Louis, 2026-12-24). Le disque est
      relu en arrière-plan quand on revient sur la page Études, et
      régulièrement (préférence « scan_auto_secondes », 0 = désactivé).
      a. Le parcours se fait dans un fil (TacheFichiers, G17) ; l'affichage
         n'est modifié que dans le fil de l'interface.
      b. Le scan périodique ne touche à l'affichage que si un fichier, une
         étude ou un projet est apparu, a disparu ou a changé d'étape
         (empreinte_scan du cœur). Un listing qui grossit ne reconstruit
         rien ; les tailles se mettent à jour en revenant sur la page.
      c. Rien n'est appliqué pendant qu'une boîte ou un menu est ouvert, ou
         qu'un bouton de la souris est enfoncé : la vue reconstruite (G27)
         détruirait le widget en cours d'usage. Le scan est refait peu après.
      d. Un scan commencé avant un rafraichir() est périmé : jeté.
      e. Aucune boîte de dialogue, aucun message de compte rendu : personne
         n'a rien demandé. Sélection, défilement et listes dépliées gardés.
      f. Le délai s'allonge si le parcours est lent (dix fois sa durée), pour
         ne pas occuper en permanence un disque réseau. Pas de scan périodique
         fenêtre minimisée ou en mode réduit.
  G36 (7.0) PASSERELLE VUE 3D → COURBES (refonte RF3) : le signal
      `vers_courbes(chemin)` de la page Vue 3D (U24 de hub_gui_vue3d) ouvre
      le CSV que l'utilisateur vient d'enregistrer dans un nouveau tracé de
      la page Courbes, et affiche cette page (geste explicite : G16 permet
      ce changement de page).
================================================================================
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSize, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from bureau import hub_theme
from bureau.hub_gui_etude import (
    ROLE_CHEMIN,
    ROLE_EN_COURS,
    ROLE_LIGNE2,
    ROLE_RESUME,
    ROLE_TYPE,
    BandeauTravaux,
    DelegueEtude,
    VueEtude,
    apercu_note,  # noqa: F401 — réexporté (utilisé par les versions antérieures)
    format_taille,
)
from bureau.hub_gui_reglages import DOMAINE_LANGUES, DOSSIER_LANGUES
from bureau.hub_gui_contexte import BarreEtude, MemoireOnglets, etude_contenant
from bureau.hub_gui_modele import PageModele
from bureau.hub_gui_vue3d import PageVue3D, declarer_extension_modele, est_modele
from bureau.hub_moniteur import EtatTravail, MoniteurReduit
from bureau.hub_notes import DialogueNotes, EntreeNote

from coeur.hub_actions import (
    archiver_et_purger,
    contenu_archive,
    restaurer_archive,
    assurer_sous_dossier,
    exporter_etude,
    creer_etude,
    creer_projet,
    importer_fichier,
    ranger_sortie,
)
from coeur.hub_core import (
    SORTIE_ARGUMENT,
    SORTIE_FICHIER,
    SORTIE_FLUX,
    SORTIE_VOISIN,
    Configuration,
    ContenuPhase,
    ErreurSimulHub,
    Etude,
    Fichier,
    Outil,
    Projet,
    Unite,
    charger_configuration,
    constituer_unites,
    empreinte_scan,
    scanner,
    sortie_voisine,
)
from coeur.hub_etat import (
    STATUT_A_REFAIRE,
    STATUT_FAIT,
    Commentaire,
    EtatEtude,
    Resume,
    ecrire_etat,
    incoherences,
    libelle_statut,
    lire_etat,
    marquer_aval_a_refaire,
    phases_aval_faites,
    prochaine_phase,
    resume,
)
from coeur.hub_reglages import chemin_local_de, lire_preferences
from coeur.hub_outils import (
    Execution,
    construire_environnement,
    decouper,
    lancer_et_suivre,
    lancer_programme,
    ouvrir_dossier,
    ouvrir_fichier,
    resoudre,
    variables_pour_unite,
)

# principal() charge et installe le catalogue (G29) : il faut le module
# entier, pas seulement tr(). Son oubli (6.4) empêchait tout démarrage, sans
# message puisque SimulHub tourne sous pythonw ; voir test_principal_demarre.
from coeur import hub_langue
from coeur.hub_langue import tr
from coeur.hub_version import lire_version

__version__ = "7.4"

# Nom du fichier de configuration, cherché à côté de ce module. Un seul endroit
# où ce nom apparaît.
NOM_CONFIG = "hub_config.ini"

# Logo de SimulHub, posé en icône de fenêtre s'il est présent (VERSION 5.6).
# Son absence n'est pas une erreur : la fenêtre garde l'icône par défaut.
NOM_LOGO = "SimulHub.ico"


# =============================================================================
# Petits widgets
# =============================================================================

@dataclass
class Travail:
    """Un lancement unitaire à l'intérieur d'un lot.

    Un lot de conversion en contient un par fichier d'entrée. Les travaux sont
    construits par la fenêtre, à partir du .ini uniquement (G1), et exécutés
    séquentiellement par TacheOutil.
    """

    arguments: list[str]
    dossier_travail: Path
    libelle: str
    fichier_sortie: Path | None = None
    # (7.4) Sortie « voisin » : (fichier écrit par l'outil, place voulue).
    a_ranger: tuple[Path, Path] | None = None
    # Numéro dans le lot COMPLET, attribué avant tout découpage. En parallèle,
    # chaque fil ne traite qu'une part de la liste : sans ce numéro global, les
    # lignes afficheraient quatre décomptes concurrents repartant de 1.
    numero: int = 0
    total: int = 1


class TacheFichiers(QThread):
    """Exécute une opération sur des fichiers dans un fil séparé (G17).

    Sert à l'export, à l'archivage et à la restauration : trois opérations qui
    lisent ou écrivent des gigaoctets et qui figeraient la fenêtre si elles
    tournaient sur place. Comme TacheOutil, ce fil ne contient AUCUNE logique —
    tout le travail est fait par hub_actions, seul module autorisé à écrire
    (G2). Il ne fait que l'appeler ailleurs et rapporter.

    `operation` reçoit une fonction d'avancement et rend ce qu'elle veut ; la
    fenêtre sait quoi en faire puisque c'est elle qui l'a fournie.

    ANNULATION : la fonction d'avancement lève une exception quand l'arrêt est
    demandé. C'est sans danger pour l'archivage, où la suppression n'a lieu
    qu'après vérification complète. Ce n'est PAS sans danger pour la
    restauration, qui laisserait des fichiers à moitié extraits : l'appelant
    n'active donc pas l'arrêt dans ce cas.
    """

    progression = Signal(int, int)
    terminee = Signal(object, str)  # résultat de l'opération, message d'erreur

    def __init__(self, operation, libelle: str, annulable: bool = False) -> None:
        super().__init__()
        self.operation = operation
        self.libelle = libelle
        self.annulable = annulable
        self._arret = False

    def demander_arret(self) -> None:
        self._arret = True

    def _avancement(self, fait: int, total: int) -> None:
        if self._arret:
            raise ErreurSimulHub(tr("Opération interrompue à votre demande."))
        self.progression.emit(fait, total)

    def run(self) -> None:  # exécuté dans le fil
        try:
            resultat = self.operation(self._avancement)
        except ErreurSimulHub as erreur:
            self.terminee.emit(None, str(erreur))
            return
        except Exception as erreur:  # noqa: BLE001 — un fil ne doit jamais mourir muet
            self.terminee.emit(None, tr("Erreur inattendue : {erreur}").format(erreur=erreur))
            return
        self.terminee.emit(resultat, "")


class PanneauTravail(QWidget):
    """Onglet de sortie d'un travail : étiquette, bouton d'arrêt, journal.

    Un par travail, et non un seul pour toute la fenêtre : plusieurs études
    peuvent travailler de front et leurs lignes de sortie seraient
    indéchiffrables si elles se mêlaient (G8).
    """

    def __init__(self, titre: str, lignes_max: int = 0) -> None:
        super().__init__()
        colonne = QVBoxLayout(self)
        colonne.setContentsMargins(6, 4, 6, 4)
        bandeau = QHBoxLayout()
        self.etiquette = QLabel(titre)
        bandeau.addWidget(self.etiquette, 1)
        self.bouton_arreter = QPushButton(tr("Arrêter"))
        hub_theme.poser_icone(self.bouton_arreter, "arreter")
        self.bouton_arreter.setToolTip(
            tr("Interrompre ce traitement. Les fichiers déjà produits restent sur "
               "le disque, rien n'est enchaîné ensuite.")
        )
        self.bouton_arreter.setEnabled(False)
        bandeau.addWidget(self.bouton_arreter)
        colonne.addLayout(bandeau)
        self.zone = QPlainTextEdit()
        self.zone.setReadOnly(True)
        self.zone.setProperty("role", "console")
        # G21 : au-delà du plafond, Qt supprime les lignes les plus anciennes.
        # 0 = illimité, comportement d'avant la version 5.3, à réserver aux
        # outils dont la sortie n'existe nulle part ailleurs.
        self.zone.setMaximumBlockCount(max(0, int(lignes_max)))
        colonne.addWidget(self.zone)

    def ajouter(self, ligne: str) -> None:
        self.zone.appendPlainText(ligne)


class TravailEnCours:
    """Tout l'état d'un traitement : ses fils, son avancement, sa sortie.

    Avant la version 5.0 tout cela vivait sur la fenêtre, ce qui interdisait
    par construction d'en avoir deux. Le regrouper ici rend la concurrence
    possible sans multiplier les attributs parallèles.

    Un travail est identifié par le CHEMIN DE SON ETUDE : c'est ce qui garantit
    qu'il ne peut jamais y en avoir deux sur la même (G8).
    """

    def __init__(self, chemin_etude: Path, nom_etude: str, libelle: str,
                 phase=None, lignes_max: int = 0) -> None:
        self.chemin_etude = chemin_etude
        self.nom_etude = nom_etude
        self.libelle = libelle
        self.phase = phase
        self.panneau = PanneauTravail(tr("{libelle} — en cours…").format(libelle=libelle), lignes_max)
        # Repères de temps pour le moniteur réduit (VERSION 5.3). En temps
        # MONOTONE et non en heure d'horloge : un changement d'heure, ou le
        # passage à l'heure d'hiver au milieu d'un calcul de nuit, afficherait
        # une durée négative.
        self.debut = time.monotonic()
        self.fin = 0.0
        # Dernière ligne de sortie reçue. Conservée ici et pas seulement dans
        # le QPlainTextEdit : avec le plafond de G21, relire la dernière ligne
        # depuis le widget coûterait un accès au document à chaque ligne.
        self.derniere_ligne = ""
        self.taches: list["TacheOutil"] = []
        self.tache_fichiers: TacheFichiers | None = None
        self.apres = None
        self.faits = 0
        self.total = 0
        self.code = 0
        self.message = ""
        self.fils_restants = 0
        # Etat EXPLICITE, et non déduit de QThread.isRunning() : entre la
        # création des fils et leur démarrage effectif, isRunning() répond
        # encore faux, et l'étude paraîtrait libre alors qu'on vient de lui
        # confier un travail. Ce drapeau ferme cette fenêtre de course.
        self.actif = False
        # Phases restant à enchaîner après ce travail (G11).
        self.file_enchainement: list = []

    @property
    def titre_onglet(self) -> str:
        return f"{self.nom_etude} — {self.libelle}"

    def en_cours(self) -> bool:
        """Vrai depuis le moment où le travail est confié jusqu'à son compte rendu.

        Volontairement plus large que « un fil tourne » : l'étude est occupée
        dès qu'on a décidé de la traiter, et le reste jusqu'à ce que le rescan
        et le marquage du statut soient faits.
        """
        return self.actif

    def arreter(self) -> None:
        for tache in self.taches:
            tache.arreter()
        if self.tache_fichiers is not None:
            self.tache_fichiers.demander_arret()

    def attendre(self, millisecondes: int = 5000) -> None:
        """Attend la fin des fils : un QThread détruit alors qu'il tourne
        encore fait planter l'application."""
        for tache in self.taches:
            tache.wait(millisecondes)
        if self.tache_fichiers is not None:
            self.tache_fichiers.wait(millisecondes)


class TacheOutil(QThread):
    """Exécute un outil dans un fil séparé et rend compte à la fenêtre (G9).

    hub_outils.lancer_et_suivre est bloquante : appelée directement, elle
    figerait la fenêtre pendant toute la durée d'un calcul, qui se compte en
    minutes. Ce fil ne contient aucune logique — il transporte des lignes et un
    code de retour (G1).
    """

    ligne_recue = Signal(str)
    progression = Signal(int, int)  # travail terminé, total
    terminee = Signal(int, str)     # code de retour, message d'erreur éventuel

    def __init__(self, travaux: list[Travail], environnement: dict | None,
                 config: Configuration | None = None) -> None:
        super().__init__()
        self.travaux = travaux
        self.config = config            # pour ranger_sortie, seul usage
        self.environnement = environnement
        self.execution = Execution()

    def run(self) -> None:  # exécuté dans le fil
        for travail in self.travaux:
            if self.execution.arret_demande:
                self.terminee.emit(-2, "")
                return
            if travail.total > 1:
                self.ligne_recue.emit(
                    f"[{travail.numero}/{travail.total}] {travail.libelle}"
                )
            try:
                code = lancer_et_suivre(
                    travail.arguments,
                    dossier_travail=travail.dossier_travail,
                    environnement=self.environnement,
                    sur_ligne=self.ligne_recue.emit,
                    execution=self.execution,
                    fichier_sortie=travail.fichier_sortie,
                )
                if code == 0 and travail.a_ranger and not self.execution.arret_demande:
                    ranger_sortie(*travail.a_ranger, self.config)   # A10 de hub_actions
            except ErreurSimulHub as erreur:
                self.terminee.emit(-1, str(erreur))
                return
            self.progression.emit(travail.numero, travail.total)
            if code != 0:
                # G10 : on s'arrête au premier échec plutôt que de répéter la
                # même erreur des centaines de fois.
                self.terminee.emit(code, "")
                return
        self.terminee.emit(0, "")

    def arreter(self) -> None:
        self.execution.arreter()


# =============================================================================
# Fenêtre principale
# =============================================================================

# G38 : fils de scan automatique non terminés. Gardés hors de la fenêtre : un
# QThread détruit pendant qu'il tourne arrête brutalement l'application, même
# si c'est la fenêtre qui disparaît.
_SCANS_EN_COURS: set[TacheFichiers] = set()

# G38 c : délai avant de refaire un scan qui n'a pas pu être affiché (ms).
DELAI_REPRISE_SCAN = 1000


class FenetreSimulHub(QMainWindow):
    """Fenêtre unique de SimulHub : rail de navigation et cinq pages (G16)."""

    # Pages du rail, dans l'ordre de la pile (G16). La page Courbes s'ajoute
    # en 6.1 : l'assistant de courbes y vit en sous-onglets (G24). La page
    # Vue 3D s'ajoute en 6.3 (G28), À LA FIN de la pile pour ne renuméroter
    # aucune page existante ; le rail la montre sous Courbes.
    # La page Modèle s'ajoute en 6.8 (G34), elle aussi à la fin de la pile ;
    # le rail la montre sous Études (ordre du travail : modèle, calcul, résultats).
    PAGE_ETUDES, PAGE_CALCULS, PAGE_COURBES, PAGE_JOURNAL, PAGE_VUE3D, PAGE_MODELE = range(6)

    def __init__(self, config: Configuration) -> None:
        super().__init__()
        self.config = config
        self.projets: list[Projet] = []
        self.journal: list[str] = []

        # Sélection courante. `chemin_selectionne` est conservé en plus des
        # objets parce que ceux-ci sont reconstruits à chaque scan (G4).
        self.chemin_selectionne: Path | None = None
        self.etude_courante: Etude | None = None
        self.etat_courant: EtatEtude | None = None

        # Travaux en cours, indexés par CHEMIN D'ETUDE : un seul par étude,
        # plusieurs études en parallèle dans la limite d'une préférence (G8).
        # Un travail terminé y reste tant que son onglet est ouvert, pour qu'on
        # puisse relire sa sortie.
        self.travaux: dict[str, TravailEnCours] = {}
        self.preferences = lire_preferences(config.chemin_ini)

        # Moniteur réduit (G19). None tant que le mode réduit n'a pas servi :
        # sa seule présence indique que la fenêtre principale est masquée.
        self.moniteur: MoniteurReduit | None = None

        # Assistants de courbes ouverts (G24). Fenêtres SANS parent : sans
        # cette liste, Python les détruirait dès la fin de la méthode qui les
        # ouvre, et rien ne les fermerait quand on quitte.
        self.assistants_courbes: list = []

        # G35 b : onglets des pages Modèle et Vue 3D retenus par étude, et
        # étude dont les onglets sont actuellement ouverts.
        self.memoires_onglets: dict[str, MemoireOnglets] = {}
        self.etude_des_onglets: str | None = None

        # Version globale (VS1 de coeur/hub_version) : savoir d'un coup d'œil
        # quelle version tourne, avant de chercher pourquoi une correction
        # récente n'apparaît pas.
        self.setWindowTitle(f"SimulHub {lire_version()}")
        # G33 : arguments de maj_simulhub.py, lancé par principal() une fois
        # la boucle Qt terminée ; None tant qu'aucune mise à jour n'est demandée.
        self.maj_a_lancer: tuple[list[str], Path] | None = None
        self.tache_recherche_maj = None
        # G38 : scan automatique. `generation_scan` augmente à chaque
        # rafraichir() et périme les scans de fond commencés avant.
        self.tache_scan: TacheFichiers | None = None
        self.generation_scan = 0
        self._scan_acces = False        # le scan en cours suit un retour sur la page
        self._scan_a_refaire = False    # retour sur la page pendant un scan
        self._debut_scan = 0.0
        self.minuteur_scan = QTimer(self)
        self.minuteur_scan.setSingleShot(True)
        self.minuteur_scan.timeout.connect(self._scan_periodique)
        self.resize(1360, 860)
        self._construire_actions()
        self._construire_corps()
        self.rafraichir()

    # --- construction --------------------------------------------------------

    def _action(self, texte: str, raccourci: str, aide: str, fonction,
                icone: str = "") -> QAction:
        """Action de fenêtre : raccourci actif même sans bouton visible."""
        action = QAction(texte, self)
        if raccourci:
            action.setShortcut(raccourci)
        action.setToolTip(aide)
        if icone:
            hub_theme.poser_icone(action, icone)
        action.triggered.connect(lambda _c=False: fonction())
        self.addAction(action)
        return action

    def _construire_actions(self) -> None:
        """Raccourcis clavier de la fenêtre (G16 réécrit en 6.0).

        Il n'y a plus de barre d'outils ni de menu : le rail porte la
        navigation, l'en-tête de l'étude porte ses actions. Les raccourcis
        restent attachés à la fenêtre et sont rappelés dans les descriptions au
        survol.
        """
        self.action_rafraichir = self._action(
            tr("Rafraîchir"), "F5", tr("Relire le disque (F5)."), self.rafraichir, "rafraichir")
        self.action_reduire = self._action(
            tr("Réduire"), "Ctrl+M",
            tr("Mode réduit (Ctrl+M) : masquer SimulHub et ne garder qu'une petite "
               "fenêtre de suivi. Les calculs en cours continuent."), self.reduire, "reduire")
        self.action_courbes = self._action(
            tr("Courbes"), "Ctrl+K",
            tr("Assistant de courbes (Ctrl+3 ou Ctrl+K) : tracer des colonnes de fichiers "
               ".csv ou .xlsx, de l'étude ou d'ailleurs. Un sous-onglet par tracé."),
            lambda: self.montrer_page(self.PAGE_COURBES), "courbes")
        self.action_reglages = self._action(
            tr("Réglages"), "Ctrl+,", tr("Réglages (Ctrl+,) : racines, outils, environnements, "
               "préférences, thème et branche principale de la carte."), self.ouvrir_reglages,
            "reglages")
        for numero, page in enumerate((self.PAGE_ETUDES, self.PAGE_CALCULS, self.PAGE_COURBES,
                                       self.PAGE_JOURNAL, self.PAGE_VUE3D, self.PAGE_MODELE), 1):
            self._action(tr("Page {numero}").format(numero=numero), f"Ctrl+{numero}", "", lambda p=page: self.montrer_page(p))

    def _bouton_rail(self, texte: str, icone: str, aide: str, page: int | None = None,
                     action: QAction | None = None) -> QToolButton:
        """Bouton du rail : icône au-dessus de son libellé, toujours écrit."""
        bouton = QToolButton()
        bouton.setText(texte)
        bouton.setToolTip(aide)
        bouton.setAccessibleName(texte)
        bouton.setProperty("role", "rail_bouton")
        bouton.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        bouton.setIconSize(QSize(20, 20))
        bouton.setFixedWidth(68)
        bouton.setMinimumHeight(54)
        hub_theme.poser_icone(bouton, icone, "rail_texte")
        if page is not None:
            bouton.setCheckable(True)
            bouton.setAutoExclusive(True)
            bouton.clicked.connect(lambda _c=False, p=page: self.montrer_page(p))
        elif action is not None:
            bouton.clicked.connect(lambda _c=False: action.trigger())
        return bouton

    def _construire_corps(self) -> None:
        """Rail à gauche, pile de pages à droite (G16)."""
        centre = QWidget()
        rangee = QHBoxLayout(centre)
        rangee.setContentsMargins(0, 0, 0, 0)
        rangee.setSpacing(0)

        # --- rail -----------------------------------------------------------
        self.rail = QWidget()
        self.rail.setProperty("role", "rail")
        colonne_rail = QVBoxLayout(self.rail)
        colonne_rail.setContentsMargins(4, 10, 4, 10)
        colonne_rail.setSpacing(4)
        logo = QLabel("SH")
        logo.setProperty("role", "logo")
        logo.setAlignment(Qt.AlignCenter)
        logo.setFixedSize(36, 36)
        colonne_rail.addWidget(logo, 0, Qt.AlignHCenter)
        colonne_rail.addSpacing(10)
        self.boutons_pages = {
            self.PAGE_ETUDES: self._bouton_rail(
                tr("Études"), "dossier", tr("Projets et études, avec leur pipeline (Ctrl+1)."),
                self.PAGE_ETUDES),
            self.PAGE_CALCULS: self._bouton_rail(
                tr("Calculs"), "calculs", tr("Traitements en cours et terminés, avec leur sortie "
                   "(Ctrl+2)."), self.PAGE_CALCULS),
            self.PAGE_COURBES: self._bouton_rail(
                tr("Courbes"), "courbes", self.action_courbes.toolTip(), self.PAGE_COURBES),
            self.PAGE_JOURNAL: self._bouton_rail(
                tr("Journal"), "journal", tr("Anomalies relevées pendant le dernier scan du disque "
                   "(Ctrl+4)."), self.PAGE_JOURNAL),
            self.PAGE_VUE3D: self._bouton_rail(
                tr("Vue 3D"), "vue3d", tr("Vue 3D des résultats .vtkhdf : champs, pas de temps, "
                   "érodés, coupe. Un sous-onglet par fichier (Ctrl+5)."), self.PAGE_VUE3D),
            self.PAGE_MODELE: self._bouton_rail(
                tr("Modèle"), "modele", tr("Pré-traitement : modèles .rad et .inp vus avant le "
                   "calcul (pièces, groupes, matériaux). Un sous-onglet par fichier (Ctrl+6)."),
                self.PAGE_MODELE),
        }
        # G16 (6.9) : rail rangé par usage, Journal en bas.
        colonne_rail.addWidget(self.boutons_pages[self.PAGE_ETUDES], 0, Qt.AlignHCenter)
        self.groupes_rail = []
        for groupe, pages in ((tr("PRÉ"), (self.PAGE_MODELE,)),
                              (tr("CALCUL"), (self.PAGE_CALCULS,)),
                              (tr("POST"), (self.PAGE_VUE3D, self.PAGE_COURBES))):
            etiquette = QLabel(groupe)
            etiquette.setProperty("role", "rail_groupe")
            etiquette.setAlignment(Qt.AlignCenter)
            colonne_rail.addSpacing(6)
            colonne_rail.addWidget(etiquette, 0, Qt.AlignHCenter)
            self.groupes_rail.append(etiquette)
            for page in pages:
                colonne_rail.addWidget(self.boutons_pages[page], 0, Qt.AlignHCenter)
        colonne_rail.addStretch(1)
        colonne_rail.addWidget(self.boutons_pages[self.PAGE_JOURNAL], 0, Qt.AlignHCenter)
        colonne_rail.addWidget(self._bouton_rail(
            tr("Réduire"), "reduire", self.action_reduire.toolTip(), action=self.action_reduire),
            0, Qt.AlignHCenter)
        colonne_rail.addWidget(self._bouton_rail(
            tr("Réglages"), "reglages", self.action_reglages.toolTip(), action=self.action_reglages),
            0, Qt.AlignHCenter)
        rangee.addWidget(self.rail)

        # G35 a : barre d'étude au-dessus de la pile des pages.
        droite_pages = QWidget()
        colonne_pages = QVBoxLayout(droite_pages)
        colonne_pages.setContentsMargins(0, 0, 0, 0)
        colonne_pages.setSpacing(0)
        self.barre_etude = BarreEtude()
        self.barre_etude.etude_choisie.connect(self.selectionner_etude)
        self.barre_etude.fichier_choisi.connect(self._ouvrir_depuis_barre)
        self.barre_etude.traitement_choisi.connect(self._voir_traitement_etude)
        colonne_pages.addWidget(self.barre_etude)
        self.pages = QStackedWidget()
        colonne_pages.addWidget(self.pages, 1)
        rangee.addWidget(droite_pages, 1)
        self.setCentralWidget(centre)

        # --- page Études : liste à gauche, étude à droite ---------------------
        self.panneau_liste = QWidget()
        self.panneau_liste.setProperty("role", "liste")
        colonne = QVBoxLayout(self.panneau_liste)
        colonne.setContentsMargins(12, 14, 12, 12)
        colonne.setSpacing(8)
        haut = QHBoxLayout()
        titre = QLabel(tr("Études"))
        titre.setProperty("role", "titre_liste")
        haut.addWidget(titre, 1)
        bouton_rafraichir = QToolButton()
        hub_theme.poser_icone(bouton_rafraichir, "rafraichir")
        bouton_rafraichir.setToolTip(self.action_rafraichir.toolTip())
        bouton_rafraichir.setProperty("role", "icone")
        bouton_rafraichir.clicked.connect(self.rafraichir)
        haut.addWidget(bouton_rafraichir)
        self.bouton_projet = QToolButton()
        hub_theme.poser_icone(self.bouton_projet, "nouveau_projet")
        self.bouton_projet.setToolTip(tr("Nouveau projet : un dossier sous la première racine "
                                         "déclarée."))
        self.bouton_projet.setProperty("role", "icone")
        self.bouton_projet.clicked.connect(self.nouveau_projet)
        haut.addWidget(self.bouton_projet)
        self.bouton_etude = QPushButton(tr("Étude"))
        hub_theme.poser_icone(self.bouton_etude, "ajouter")
        self.bouton_etude.setToolTip(tr("Nouvelle étude dans le projet sélectionné, avec son "
                                        "squelette de sous-dossiers. Sélectionnez d'abord un projet."))
        self.bouton_etude.clicked.connect(self.nouvelle_etude)
        haut.addWidget(self.bouton_etude)
        colonne.addLayout(haut)

        self.filtre = QLineEdit()
        self.filtre.setPlaceholderText(tr("Filtrer projets et études…"))
        self.filtre.setClearButtonEnabled(True)
        self.filtre.addAction(hub_theme.icone("rechercher"), QLineEdit.LeadingPosition)
        self.filtre.textChanged.connect(self._appliquer_filtre)
        colonne.addWidget(self.filtre)

        self.arbre = QTreeWidget()
        self.arbre.setHeaderHidden(True)
        self.arbre.setColumnCount(1)
        self.arbre.setRootIsDecorated(False)
        # Aucune indentation : le dessin des projets (petites capitales) et des
        # études (cartes) suffit à montrer la hiérarchie, et la zone
        # d'indentation se colorait à la sélection hors du dessin du délégué.
        self.arbre.setIndentation(0)
        self.arbre.setMouseTracking(True)
        self.arbre.setProperty("role", "liste_etudes")
        self.arbre.setItemDelegate(DelegueEtude(self.arbre))
        self.arbre.currentItemChanged.connect(self._selection_changee)
        colonne.addWidget(self.arbre, 1)

        # Colonne de droite : la vue défile, le bandeau des calculs reste.
        self.vue = VueEtude(self)
        self.zone_droite = QScrollArea()
        self.zone_droite.setWidgetResizable(True)
        self.zone_droite.setWidget(self.vue)
        self.bandeau = BandeauTravaux(self)
        droite = QWidget()
        colonne_droite = QVBoxLayout(droite)
        colonne_droite.setContentsMargins(0, 0, 0, 0)
        colonne_droite.setSpacing(0)
        colonne_droite.addWidget(self.zone_droite, 1)
        colonne_droite.addWidget(self.bandeau)

        separateur = QSplitter(Qt.Horizontal)
        separateur.addWidget(self.panneau_liste)
        separateur.addWidget(droite)
        separateur.setStretchFactor(0, 0)
        separateur.setStretchFactor(1, 1)
        separateur.setSizes([300, 1000])
        self.pages.addWidget(separateur)

        # --- page Calculs : un onglet par travail (G8) ------------------------
        page_calculs = QWidget()
        colonne_calculs = QVBoxLayout(page_calculs)
        colonne_calculs.setContentsMargins(16, 14, 16, 12)
        titre_calculs = QLabel(tr("Calculs"))
        titre_calculs.setProperty("role", "titre_liste")
        colonne_calculs.addWidget(titre_calculs)
        self.aucun_travail = QLabel(
            tr("Aucun traitement pour l'instant. Lancez une phase depuis la page Études : "
               "sa sortie s'affichera ici, dans un onglet."))
        self.aucun_travail.setProperty("role", "vide")
        self.aucun_travail.setWordWrap(True)
        colonne_calculs.addWidget(self.aucun_travail)
        self.onglets_travaux = QTabWidget()
        self.onglets_travaux.setTabsClosable(True)
        self.onglets_travaux.setDocumentMode(True)
        self.onglets_travaux.tabCloseRequested.connect(self._fermer_onglet)
        colonne_calculs.addWidget(self.onglets_travaux, 1)
        self.pages.addWidget(page_calculs)

        # --- page Courbes : un sous-onglet par tracé (G24, 6.1) -----------------
        # Construite vide : l'assistant (numpy, matplotlib) n'est importé qu'à
        # l'ouverture du premier tracé.
        page_courbes = QWidget()
        colonne_courbes = QVBoxLayout(page_courbes)
        colonne_courbes.setContentsMargins(16, 14, 16, 12)
        haut_courbes = QHBoxLayout()
        titre_courbes = QLabel(tr("Courbes"))
        titre_courbes.setProperty("role", "titre_liste")
        haut_courbes.addWidget(titre_courbes, 1)
        bouton_ouvrir_modele = QPushButton(tr("Ouvrir un modèle…"))
        hub_theme.poser_icone(bouton_ouvrir_modele, "dossier_ouvert")
        bouton_ouvrir_modele.setToolTip(tr("Ouvrir un modèle de tracé (.courbes.json) dans un "
                                           "nouveau sous-onglet."))
        bouton_ouvrir_modele.clicked.connect(self.choisir_modele_courbes)
        haut_courbes.addWidget(bouton_ouvrir_modele)
        bouton_nouveau_trace = QPushButton(tr("Nouveau tracé"))
        hub_theme.poser_icone(bouton_nouveau_trace, "ajouter")
        bouton_nouveau_trace.setToolTip(tr("Ouvrir un tracé vide dans un nouveau sous-onglet ; "
                                           "ajoutez-y ensuite des fichiers sources."))
        bouton_nouveau_trace.clicked.connect(lambda: self.ouvrir_assistant_courbes())
        haut_courbes.addWidget(bouton_nouveau_trace)
        colonne_courbes.addLayout(haut_courbes)
        self.aucun_trace = QLabel(
            tr("Aucun tracé ouvert. Créez un nouveau tracé, ouvrez un modèle, ou depuis une "
               "étude : clic droit sur un fichier .csv, « Tracer dans l'assistant de courbes »."))
        self.aucun_trace.setProperty("role", "vide")
        self.aucun_trace.setWordWrap(True)
        colonne_courbes.addWidget(self.aucun_trace)
        self.onglets_courbes = QTabWidget()
        self.onglets_courbes.setTabsClosable(True)
        self.onglets_courbes.setDocumentMode(True)
        self.onglets_courbes.setMovable(True)
        self.onglets_courbes.tabCloseRequested.connect(self._fermer_onglet_courbes)
        colonne_courbes.addWidget(self.onglets_courbes, 1)
        self.pages.addWidget(page_courbes)

        # --- page Journal -------------------------------------------------------
        page_journal = QWidget()
        colonne_journal = QVBoxLayout(page_journal)
        colonne_journal.setContentsMargins(16, 14, 16, 12)
        titre_journal = QLabel(tr("Journal du scan"))
        titre_journal.setProperty("role", "titre_liste")
        colonne_journal.addWidget(titre_journal)
        aide_journal = QLabel(
            tr("Ce que le dernier parcours du disque n'a pas pu ranger : dossiers ignorés, "
               "fichiers non classés, racines introuvables. Rien ici n'empêche de travailler."))
        aide_journal.setProperty("role", "secondaire")
        aide_journal.setWordWrap(True)
        colonne_journal.addWidget(aide_journal)
        self.zone_journal = QPlainTextEdit()
        self.zone_journal.setReadOnly(True)
        self.zone_journal.setProperty("role", "console")
        colonne_journal.addWidget(self.zone_journal, 1)
        self.pages.addWidget(page_journal)

        # --- page Vue 3D : un sous-onglet par fichier (G28, 6.3) ----------------
        # Construite sans VTK : il n'est importé qu'à l'ouverture d'un fichier.
        self.page_vue3d = PageVue3D(
            dossier_depart=lambda: self.etude_courante.chemin if self.etude_courante else None)
        self.page_vue3d.nombre_change.connect(lambda _n: self._actualiser_rail())
        self.page_vue3d.vers_courbes.connect(lambda c: self._ouvrir_dans_courbes([Path(c)]))  # G36
        self.pages.addWidget(self.page_vue3d)

        # --- page Modèle : pré-traitement, séparé des résultats (G34, 6.8) ------
        self.page_modele = PageModele(
            dossier_depart=lambda: self.etude_courante.chemin if self.etude_courante else None)
        self.page_modele.nombre_change.connect(lambda _n: self._actualiser_rail())
        self._poser_regles_modele()                                     # G37
        self.pages.addWidget(self.page_modele)

        self.montrer_page(self.PAGE_ETUDES)
        self.statusBar().showMessage(tr("Prêt."))

    # --- navigation (G16) ------------------------------------------------------

    def montrer_page(self, page: int) -> None:
        """Affiche une page du rail et coche son bouton.

        Revenir sur la page Études relit le disque en arrière-plan (G38).
        """
        arrivee = page == self.PAGE_ETUDES and self.pages.currentIndex() != page
        self.pages.setCurrentIndex(page)
        bouton = self.boutons_pages.get(page)
        if bouton is not None:
            bouton.setChecked(True)
        self._actualiser_barre()
        if arrivee:
            self.demander_scan(acces=True)

    def montrer_travail(self, identifiant: str) -> None:
        """Ouvre la page Calculs sur l'onglet d'un travail (bandeau, « Voir »)."""
        travail = self.travaux.get(identifiant)
        if travail is not None:
            index = self.onglets_travaux.indexOf(travail.panneau)
            if index >= 0:
                self.onglets_travaux.setCurrentIndex(index)
        self.montrer_page(self.PAGE_CALCULS)

    # --- contexte de l'étude sur les pages de travail (G35) -------------------

    # Nom de page de la clé `page` du .ini (I24) pour chaque page à barre ;
    # Calculs n'a pas de fichiers mais montre le traitement de l'étude.
    PAGES_A_BARRE = {PAGE_MODELE: "modele", PAGE_VUE3D: "vue3d",
                     PAGE_COURBES: "courbes", PAGE_CALCULS: ""}

    def _projet_selectionne(self) -> Projet | None:
        """Projet de la sélection : le projet lui-même ou celui de l'étude."""
        if self.chemin_selectionne is None:
            return None
        for projet in self.projets:
            if str(projet.chemin) == str(self.chemin_selectionne):
                return projet
            if any(str(e.chemin) == str(self.chemin_selectionne) for e in projet.etudes):
                return projet
        return None

    def _actualiser_barre(self) -> None:
        """Remplit la barre d'étude pour la page affichée (G35 a)."""
        if not hasattr(self, "barre_etude"):
            return
        page = self.pages.currentIndex()
        if page not in self.PAGES_A_BARRE:
            self.barre_etude.hide()
            return
        self.barre_etude.show()
        projet = self._projet_selectionne()
        etude = self.etude_courante
        fichiers, suivi, traitement = [], "", ""
        if etude is not None:
            suivi = self._donnees_liste(etude)[1]
            nom_page = self.PAGES_A_BARRE[page]
            if nom_page:
                fichiers = [(f.nom, str(f.chemin))
                            for f in etude.fichiers_pour_page(self.config, nom_page)]
            elif (travail := self.travail_de(etude.chemin)) is not None:
                traitement = travail.libelle
        self.barre_etude.afficher(
            projet.nom if projet else "", etude.nom if etude else "", suivi,
            [(e.nom, str(e.chemin)) for e in projet.etudes] if projet else [],
            fichiers, traitement)

    def selectionner_etude(self, chemin: str) -> None:
        """Sélectionne une étude dans la liste (menu de la barre, G35 a)."""
        for i in range(self.arbre.topLevelItemCount()):
            element_projet = self.arbre.topLevelItem(i)
            for j in range(element_projet.childCount()):
                element = element_projet.child(j)
                if element.data(0, ROLE_CHEMIN) == str(chemin):
                    self.arbre.setCurrentItem(element)
                    return

    def _ouvrir_depuis_barre(self, chemin: str) -> None:
        """Un fichier de la barre s'ouvre dans la page affichée."""
        page = self.pages.currentIndex()
        if page == self.PAGE_MODELE:
            self.page_modele.ouvrir(Path(chemin))
        elif page == self.PAGE_VUE3D:
            self.page_vue3d.ouvrir(Path(chemin))
        elif page == self.PAGE_COURBES:
            self._ouvrir_dans_courbes([Path(chemin)])

    def _voir_traitement_etude(self) -> None:
        """Bouton « Voir : … » de la barre, page Calculs."""
        if self.etude_courante is not None:
            travail = self.travail_de(self.etude_courante.chemin)
            if travail is not None:
                self.montrer_travail(str(self.etude_courante.chemin))

    def _ranger_onglets(self, etude: Etude) -> None:
        """Ferme les onglets d'une autre étude et rouvre ceux de celle-ci (G35 b).

        Ne fait rien si l'étude est celle dont les onglets sont déjà ouverts
        (rafraîchissement, resélection). Un onglet hors de toute étude reste
        (CX4 de hub_gui_contexte).
        """
        cle = str(etude.chemin)
        if cle == self.etude_des_onglets:
            return
        etudes = [e for p in self.projets for e in p.etudes]
        for nom_page, page in (("modele", self.page_modele), ("vue3d", self.page_vue3d)):
            memoire = self.memoires_onglets.setdefault(nom_page, MemoireOnglets())
            courant = page.chemin_courant()
            a_fermer: dict[str, list[Path]] = {}
            for chemin in page.chemins_ouverts():
                proprietaire = etude_contenant(chemin, etudes)
                if proprietaire is not None and str(proprietaire.chemin) != cle:
                    a_fermer.setdefault(str(proprietaire.chemin), []).append(chemin)
            for cle_autre, chemins in a_fermer.items():
                memoire.retenir(cle_autre, chemins, courant if courant in chemins else None)
                page.fermer_chemins(chemins)
            retenus = memoire.reprendre(cle)
            page.rouvrir(retenus.chemins, retenus.courant)
        self.etude_des_onglets = cle

    def _actualiser_rail(self) -> None:
        """Compteurs du rail : travaux actifs, lignes du journal."""
        actifs = len(self.travaux_actifs())
        self.boutons_pages[self.PAGE_CALCULS].setText(tr("Calculs · {actifs}").format(actifs=actifs) if actifs else tr("Calculs"))
        vues = self.page_vue3d.nombre() if hasattr(self, "page_vue3d") else 0
        self.boutons_pages[self.PAGE_VUE3D].setText(tr("Vue 3D · {vues}").format(vues=vues) if vues else tr("Vue 3D"))
        modeles = self.page_modele.nombre() if hasattr(self, "page_modele") else 0
        self.boutons_pages[self.PAGE_MODELE].setText(
            tr("Modèle · {modeles}").format(modeles=modeles) if modeles else tr("Modèle"))
        anomalies = len(self.journal)
        self.boutons_pages[self.PAGE_JOURNAL].setText(
            tr("Journal · {anomalies}").format(anomalies=anomalies) if anomalies else tr("Journal"))
        self.aucun_travail.setVisible(self.onglets_travaux.count() == 0)
        self._actualiser_barre()
        self.aucun_trace.setVisible(self.onglets_courbes.count() == 0)
        self.onglets_courbes.setVisible(self.onglets_courbes.count() > 0)

    # --- lecture du disque ---------------------------------------------------

    def rafraichir(self) -> None:
        """Rescanne toutes les racines et reconstruit la liste des études.

        Volontairement complet plutôt qu'incrémental : c'est le seul moyen
        simple de garantir que l'affichage correspond au disque, y compris
        après une modification faite hors de SimulHub.
        """
        self.generation_scan += 1                                       # G38 d
        self._programmer_scan()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            projets, journal = scanner(self.config)
        except ErreurSimulHub as erreur:  # G3
            QApplication.restoreOverrideCursor()
            self._erreur(tr("Scan impossible"), str(erreur))
            return
        QApplication.restoreOverrideCursor()

        self.projets = projets
        self._peupler_arbre()
        self._poser_journal(journal)
        self._actualiser_rail()
        nb_etudes = sum(len(p.etudes) for p in self.projets)
        self.statusBar().showMessage(
            tr("{n} projet(s), {nb_etudes} étude(s), "
               "{n2} ligne(s) de journal.").format(n=len(self.projets), nb_etudes=nb_etudes, n2=len(self.journal))
        )

    def _poser_journal(self, journal: list[str]) -> None:
        """Retient et affiche le journal d'un scan."""
        # I22 c : sections du fichier local ignorées (renommées par une
        # mise à jour). Non bloquant, mais à montrer : l'utilisateur
        # croirait sinon son réglage appliqué.
        self.journal = list(self.config.avertissements) + journal
        self.zone_journal.setPlainText("\n".join(self.journal) or tr("Aucune anomalie."))

    # --- scan automatique (G38) ------------------------------------------------

    def _programmer_scan(self, minimum_ms: int = 0) -> None:
        """Arme le prochain scan périodique, ou l'annule si désactivé."""
        periode = int(self.preferences.get("scan_auto_secondes")) * 1000
        if periode:
            self.minuteur_scan.start(max(periode, minimum_ms))
        else:
            self.minuteur_scan.stop()

    def _scan_periodique(self) -> None:
        if self.isMinimized() or self.moniteur is not None:             # G38 f
            self._programmer_scan()
            return
        self.demander_scan()

    def demander_scan(self, acces: bool = False) -> None:
        """Relit le disque en arrière-plan (G38).

        `acces` : l'utilisateur vient d'arriver sur la page Études. Les
        tailles sont alors mises à jour aussi, pas seulement la liste des
        fichiers. Si un scan tourne déjà, il a pu passer avant l'écriture du
        fichier attendu : on en refait un derrière.
        """
        if self.tache_scan is not None:
            self._scan_a_refaire = self._scan_a_refaire or acces
            return
        self.minuteur_scan.stop()
        config = self.config
        tache = TacheFichiers(lambda _avancement: scanner(config), "scan")
        tache.generation = self.generation_scan
        self.tache_scan = tache
        self._scan_acces = acces
        self._debut_scan = time.monotonic()
        _SCANS_EN_COURS.difference_update([t for t in _SCANS_EN_COURS if t.isFinished()])
        _SCANS_EN_COURS.add(tache)
        tache.terminee.connect(self._scan_termine)
        tache.start()

    def _scan_termine(self, resultat: object, erreur: str) -> None:
        """Reçoit un scan de fond, dans le fil de l'interface."""
        tache, self.tache_scan = self.tache_scan, None
        acces, self._scan_acces = self._scan_acces, False
        a_refaire, self._scan_a_refaire = self._scan_a_refaire, False
        duree_ms = int((time.monotonic() - self._debut_scan) * 1000)
        self._programmer_scan(10 * duree_ms)                            # G38 f
        if a_refaire:
            self.demander_scan(acces=True)
            return
        if tache is None or tache.generation != self.generation_scan:   # G38 d
            return
        if erreur:
            # G38 e : pas de boîte. Le prochain F5 dira l'erreur en clair.
            self.statusBar().showMessage(tr("Scan automatique impossible : {erreur}").format(erreur=erreur))
            return
        projets, journal = resultat
        if (QApplication.activeModalWidget() is not None
                or QApplication.activePopupWidget() is not None
                or QApplication.mouseButtons() != Qt.NoButton):         # G38 c
            QTimer.singleShot(DELAI_REPRISE_SCAN, self,
                              lambda: self.demander_scan(acces=acces))
            return
        self._appliquer_scan(projets, journal, exact=acces)

    def _appliquer_scan(self, projets: list[Projet], journal: list[str],
                        exact: bool) -> None:
        """Affiche un scan de fond s'il apporte quelque chose (G38 b, e).

        `exact` : comparer aussi les tailles et les dates.
        """
        journal_change = list(self.config.avertissements) + journal != self.journal
        if exact:
            change = projets != self.projets
        else:
            change = empreinte_scan(projets) != empreinte_scan(self.projets)
        if change:
            listes = self.vue.etat_des_listes()
            barres = [(b, b.value()) for b in (self.arbre.verticalScrollBar(),
                                               self.zone_droite.verticalScrollBar())]
            self.projets = projets
            self._peupler_arbre()
            self.vue.restaurer_listes(listes)

            def replacer() -> None:
                for barre, valeur in barres:
                    barre.setValue(valeur)
            # Au tour suivant : la vue neuve n'a pas encore sa hauteur ici.
            QTimer.singleShot(0, self, replacer)
        if journal_change:
            self._poser_journal(journal)
        if change or journal_change:
            self._actualiser_rail()

    def _donnees_liste(self, etude: Etude) -> tuple[Resume, str, bool]:
        """Décompte, ligne d'état et « occupée » d'une étude, pour la liste.

        Lit le fichier d'état de l'étude (petit fichier JSON) : c'était la
        limite connue n° 5 de la version 5, levée en 6.0 parce que la liste
        montre maintenant l'avancement. Le décompte et la suggestion viennent
        de hub_etat (G1).
        """
        etat = lire_etat(etude.chemin, self.config)
        decompte = resume(etat, self.config)
        travail = self.travail_de(etude.chemin)
        if travail is not None:
            return decompte, tr("{libelle} en cours").format(libelle=travail.libelle), True
        if not etat.lisible:
            return decompte, tr("État illisible : écriture bloquée"), False
        suggeree = prochaine_phase(etat, etude.contenu_par_phase(self.config), self.config,
                                   preference_branche=self.preferences.get("branche_principale"))
        if suggeree:
            return decompte, tr("Prochaine : {libelle_phase}").format(libelle_phase=self.config.libelle_phase(suggeree)), False
        if decompte.total and decompte.faites == decompte.total:
            return decompte, tr("Toutes les phases sont faites"), False
        return decompte, tr("Pas de suggestion"), False

    def _remplir_element_etude(self, element: QTreeWidgetItem, etude: Etude) -> None:
        """Pose sur un élément de la liste ce que DelegueEtude dessine."""
        decompte, ligne2, occupee = self._donnees_liste(etude)
        element.setData(0, ROLE_RESUME, decompte)
        element.setData(0, ROLE_LIGNE2, ligne2)
        element.setData(0, ROLE_EN_COURS, occupee)
        element.setToolTip(0, tr("{chemin}\n{nombre_fichiers} fichier(s), "
                                 "{taille}").format(chemin=etude.chemin, nombre_fichiers=etude.nombre_fichiers, taille=format_taille(etude.taille)))

    def _peupler_arbre(self) -> None:
        """Reconstruit la liste des études et restaure la sélection (G4)."""
        self.arbre.blockSignals(True)
        self.arbre.clear()
        a_reselectionner = None

        for projet in self.projets:
            element_projet = QTreeWidgetItem([projet.nom])
            element_projet.setData(0, ROLE_TYPE, "projet")
            element_projet.setData(0, ROLE_CHEMIN, str(projet.chemin))
            element_projet.setToolTip(0, tr("{chemin}\n{n} étude(s)").format(chemin=projet.chemin, n=len(projet.etudes)))
            self.arbre.addTopLevelItem(element_projet)

            for etude in projet.etudes:
                element_etude = QTreeWidgetItem([etude.nom])
                element_etude.setData(0, ROLE_TYPE, "etude")
                element_etude.setData(0, ROLE_CHEMIN, str(etude.chemin))
                if not etude.a_fichier_depart(self.config):
                    # Signalement, pas une erreur : une étude sans géométrie
                    # existe quand même (I3 du cœur).
                    police = element_etude.font(0)
                    police.setItalic(True)
                    element_etude.setFont(0, police)
                self._remplir_element_etude(element_etude, etude)
                element_projet.addChild(element_etude)
                if str(etude.chemin) == str(self.chemin_selectionne):
                    a_reselectionner = element_etude

            if str(projet.chemin) == str(self.chemin_selectionne):
                a_reselectionner = element_projet

        self.arbre.expandAll()
        self.arbre.blockSignals(False)

        if a_reselectionner is not None:
            self.arbre.setCurrentItem(a_reselectionner)
            # setCurrentItem n'émet rien si l'élément était déjà « courant »
            # avant le clear : on réaffiche explicitement.
            self._selection_changee()
        else:
            self._afficher_vide()
        self._appliquer_filtre(self.filtre.text())

    def _actualiser_element_arbre(self, chemin_etude: Path) -> None:
        """Met à jour la ligne d'une étude après un changement d'état, sans
        rescanner le disque."""
        etude = self._etude_par_chemin(chemin_etude)
        if etude is None:
            return
        for i in range(self.arbre.topLevelItemCount()):
            projet = self.arbre.topLevelItem(i)
            for j in range(projet.childCount()):
                element = projet.child(j)
                if element.data(0, ROLE_CHEMIN) == str(chemin_etude):
                    self._remplir_element_etude(element, etude)
                    self.arbre.viewport().update()
                    return

    def _appliquer_filtre(self, texte: str) -> None:
        """Masque ce qui ne correspond pas, en gardant les projets utiles.

        Un projet reste visible si son nom correspond OU si l'une de ses études
        correspond : sans cela, filtrer sur un nom d'étude ferait disparaître
        la ligne du projet et donc l'étude avec elle.
        """
        motif = texte.strip().lower()
        for i in range(self.arbre.topLevelItemCount()):
            projet = self.arbre.topLevelItem(i)
            projet_correspond = motif in projet.text(0).lower()
            enfants_visibles = 0
            for j in range(projet.childCount()):
                etude = projet.child(j)
                visible = (not motif) or projet_correspond or motif in etude.text(0).lower()
                etude.setHidden(not visible)
                enfants_visibles += int(visible)
            projet.setHidden(bool(motif) and not projet_correspond and enfants_visibles == 0)

    # --- sélection -----------------------------------------------------------

    def _objet_selectionne(self) -> tuple[str, object] | tuple[None, None]:
        """Retourne ("projet"|"etude", objet) pour la ligne courante de l'arbre."""
        element = self.arbre.currentItem()
        if element is None:
            return None, None
        type_element = element.data(0, ROLE_TYPE)
        chemin = element.data(0, ROLE_CHEMIN)
        for projet in self.projets:
            if str(projet.chemin) == chemin:
                return "projet", projet
            for etude in projet.etudes:
                if str(etude.chemin) == chemin:
                    return "etude", etude
        return type_element, None

    def _selection_changee(self, *_args) -> None:
        type_objet, objet = self._objet_selectionne()
        self.etude_courante = None
        self.etat_courant = None

        if objet is None:
            self.chemin_selectionne = None
            self._afficher_vide()
        elif type_objet == "projet":
            self.chemin_selectionne = objet.chemin
            self.vue.afficher_projet(objet)
        else:
            self.chemin_selectionne = objet.chemin
            self.etude_courante = objet
            self._afficher_etude(objet)
            self._ranger_onglets(objet)                                  # G35 b
        self.bouton_etude.setEnabled(type_objet == "projet")
        self._actualiser_barre()

    # --- panneau de l'étude ---------------------------------------------------

    def _afficher_vide(self) -> None:
        # Sans projet sélectionné, « Étude » ne saurait pas où créer.
        self.bouton_etude.setEnabled(False)
        if not self.projets:
            message = (tr("Aucun projet trouvé. Créez un projet avec le bouton à côté de "
                          "« Étude », ou déclarez le dossier de vos simulations dans les "
                          "Réglages (onglet Racines)."))
        else:
            message = (tr("Sélectionnez une étude dans la liste de gauche pour voir son "
                          "pipeline. Pour en créer une : choisissez un projet, puis « Étude »."))
        self.vue.afficher_vide(message)

    def _disponible(self) -> bool:
        """Vrai si l'étude affichée peut lancer un traitement (G8)."""
        if self.etude_courante is None:
            return False
        occupee = self.travail_de(self.etude_courante.chemin) is not None
        complet = len(self.travaux_actifs()) >= int(self.preferences.get("etudes_simultanees"))
        return not occupee and not complet

    def _afficher_etude(self, etude: Etude) -> None:
        """Construit la vue de l'étude : en-tête, carte, détail de la phase."""
        self.etat_courant = lire_etat(etude.chemin, self.config)
        par_phase = etude.contenu_par_phase(self.config)
        occupee = self.travail_de(etude.chemin) is not None
        self.vue.afficher_etude(
            etude=etude,
            etat=self.etat_courant,
            par_phase=par_phase,
            resume=resume(self.etat_courant, self.config),
            prochaine=prochaine_phase(self.etat_courant, par_phase, self.config, occupee,
                                      self.preferences.get("branche_principale")),
            disponible=self._disponible(),
            archives=self._archives_de(etude),
            incoherences=incoherences(self.etat_courant, par_phase, self.config),
            a_fichier_depart=etude.a_fichier_depart(self.config),
        )

    def _reafficher_etude(self) -> None:
        """Après un changement d'état : vue et ligne de liste à jour, sans
        rescanner le disque. La phase regardée est conservée (V6)."""
        if self.etude_courante is not None:
            self._afficher_etude(self.etude_courante)
            self._actualiser_element_arbre(self.etude_courante.chemin)

    def choisir_outil(self, identifiant_phase: str, identifiant_outil: str) -> None:
        """Retient l'outil choisi pour une phase (même préférence que les
        réglages, « outil_par_phase »), puis réaffiche."""
        choix = dict(self.preferences.get("outil_par_phase") or {})
        choix[identifiant_phase] = identifiant_outil
        try:
            self.preferences.definir("outil_par_phase", choix)
            self.preferences.enregistrer()
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Choix d'outil non enregistré"), str(erreur))
            return
        outil = self.config.outils.get(identifiant_outil)
        self.statusBar().showMessage(
            tr("« {libelle_phase} » : outil "
               "{valeur}.").format(libelle_phase=self.config.libelle_phase(identifiant_phase), valeur=outil.libelle if outil else identifiant_outil))
        self._reafficher_etude()

    # --- commentaires (VERSION 5.4) ------------------------------------------

    def _entrees_notes(self, commentaires: list[Commentaire]) -> list[EntreeNote]:
        """Traduit l'historique de hub_etat en entrées affichables (N1).

        Les identifiants de statut et de phase deviennent des libellés ICI,
        parce que c'est l'interface qui a la configuration : hub_notes ne doit
        rien savoir du pipeline.
        """
        return [
            EntreeNote(
                date=commentaire.date,
                texte=commentaire.texte,
                statut=libelle_statut(commentaire.statut),
                aval=[self.config.libelle_phase(i) for i in commentaire.aval],
                anterieur=commentaire.anterieur,
            )
            for commentaire in commentaires
        ]

    def _etat_frais(self) -> EtatEtude | None:
        """Relit l'état de l'étude affichée sur le disque (G23).

        Returns:
            L'état relu, ou None s'il n'y a pas d'étude affichée.
        """
        if self.etude_courante is None:
            return None
        self.etat_courant = lire_etat(self.etude_courante.chemin, self.config)
        return self.etat_courant

    def ouvrir_notes_phase(self, identifiant_phase: str) -> None:
        """Affiche l'historique d'une phase et enregistre un éventuel ajout (G22)."""
        etat = self._etat_frais()  # G23
        if etat is None:
            return
        libelle = self.config.libelle_phase(identifiant_phase)
        boite = DialogueNotes(
            self, tr("Commentaires — {libelle}").format(libelle=libelle),
            self._entrees_notes(etat.commentaires(identifiant_phase)),
            lecture_seule=not etat.lisible,
            introduction=etat.message if not etat.lisible else "",
        )
        if boite.exec() != QDialog.Accepted:
            return
        texte = boite.texte()
        if texte is None:
            return
        try:
            etat.ajouter_commentaire(identifiant_phase, texte)
            ecrire_etat(etat)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Commentaire non enregistré"), str(erreur))
            return
        self.statusBar().showMessage(tr("Commentaire ajouté à « {libelle} ».").format(libelle=libelle))
        self._reafficher_etude()

    def ouvrir_notes_etude(self) -> None:
        """Affiche l'historique de l'étude entière et enregistre un ajout (G22)."""
        etat = self._etat_frais()  # G23
        if etat is None:
            return
        boite = DialogueNotes(
            self, tr("Notes de l'étude — {nom}").format(nom=self.etude_courante.nom),
            self._entrees_notes(etat.commentaires_etude()),
            lecture_seule=not etat.lisible,
            introduction=etat.message if not etat.lisible else "",
        )
        if boite.exec() != QDialog.Accepted:
            return
        texte = boite.texte()
        if texte is None:
            return
        try:
            etat.ajouter_commentaire_etude(texte)
            ecrire_etat(etat)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Note non enregistrée"), str(erreur))
            return
        self.statusBar().showMessage(tr("Note ajoutée à l'étude."))
        self._reafficher_etude()

    # --- écritures d'état ----------------------------------------------------

    def enregistrer_statut(self, identifiant_phase: str, statut: str) -> bool:
        """Enregistre immédiatement un changement de statut (G2).

        L'enregistrement est automatique plutôt que soumis à un bouton
        « Enregistrer » : un état qu'on oublie de sauver ne vaut rien. Le refus
        d'écriture (E3, fichier abîmé) est remonté à l'utilisateur.

        Passer à « à refaire » ouvre d'abord la boîte de commentaire (VERSION
        5.4) : c'est le moment où l'on sait CE qu'il faut refaire, et le besoin
        à l'origine des commentaires. Le texte est facultatif ; « Annuler »
        annule aussi le changement de statut.

        Returns:
            Vrai si le statut a été enregistré, faux sinon (annulation ou
            échec). La puce de statut s'en sert pour revenir à l'affichage
            précédent. Sur succès, la vue est réaffichée APRES le retour (au
            prochain tour de la boucle d'événements) : la reconstruire ici
            détruirait la puce pendant qu'elle traite son propre clic.
        """
        if self.etude_courante is None or self.etat_courant is None:
            return False
        libelle = self.config.libelle_phase(identifiant_phase)

        texte: str | None = None
        if statut == STATUT_A_REFAIRE:
            boite = DialogueNotes(
                self, tr("À refaire — {libelle}").format(libelle=libelle),
                self._entrees_notes(self.etat_courant.commentaires(identifiant_phase)),
                introduction=(
                    tr("« {libelle} » va passer à « À refaire ».\n"
                       "Notez ce qu'il faudra modifier : c'est ce qu'on a oublié "
                       "quelques semaines plus tard.").format(libelle=libelle)
                ),
                facultatif=True,
                libelle_ok=tr("Enregistrer"),
            )
            if boite.exec() != QDialog.Accepted:
                return False
            texte = boite.texte()

        try:
            self.etat_courant.definir(identifiant_phase, statut)
            if texte:
                # Après definir() : le commentaire porte donc le NOUVEAU
                # statut, celui qu'il explique.
                self.etat_courant.ajouter_commentaire(identifiant_phase, texte)
            ecrire_etat(self.etat_courant)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Enregistrement de l'avancement impossible"), str(erreur))
            return False
        self.statusBar().showMessage(
            f"« {libelle} » : {libelle_statut(statut)}."
        )
        # La fenêtre sert de contexte : si elle est détruite d'ici là, la
        # minuterie est annulée au lieu d'appeler une vue disparue.
        QTimer.singleShot(0, self, self._reafficher_etude)
        return True

    def marquer_aval(self, identifiant_phase: str) -> None:
        """Propose de marquer « à refaire » les phases en aval qui étaient faites.

        On montre la liste AVANT d'écrire : c'est une modification en cascade,
        elle ne doit pas se produire sans que l'utilisateur voie sa portée.

        Depuis la version 5.4, la confirmation est la boîte des commentaires :
        la raison du retour en arrière s'écrit au même endroit. Elle est
        enregistrée sur la phase DE DEPART seulement, avec la liste des phases
        touchées (voir marquer_aval_a_refaire dans hub_etat).
        """
        etat = self._etat_frais()  # G23
        if etat is None:
            return
        concernees = phases_aval_faites(etat, identifiant_phase, self.config)
        if not concernees:
            self.statusBar().showMessage(
                tr("Aucune phase en aval n'était déclarée faite.")
            )
            return

        libelle = self.config.libelle_phase(identifiant_phase)
        liste = "\n".join(f"  • {self.config.libelle_phase(i)}" for i in concernees)
        boite = DialogueNotes(
            self, tr("Marquer l'aval à refaire"),
            self._entrees_notes(etat.commentaires(identifiant_phase)),
            introduction=(
                tr("Ces phases passeront de « Fait » à « À refaire » :\n\n{liste}\n\n"
                   "Le commentaire éventuel sera rangé sur « {libelle} ».").format(liste=liste, libelle=libelle)
            ),
            facultatif=True,
            libelle_ok=tr("Marquer à refaire"),
        )
        if boite.exec() != QDialog.Accepted:
            return

        try:
            modifiees = marquer_aval_a_refaire(
                etat, identifiant_phase, self.config,
                commentaire=boite.texte() or "",
            )
            ecrire_etat(etat)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Enregistrement impossible"), str(erreur))
            return

        self.statusBar().showMessage(tr("{n} phase(s) marquée(s) à refaire.").format(n=len(modifiees)))
        self._reafficher_etude()

    # --- lancement suivi d'un outil de phase (G8, G9) ------------------------

    def _outil_de(self, phase) -> Outil | None:
        """Outil à lancer pour une phase, préférence de l'utilisateur comprise.

        Passe par hub_core, qui porte la règle de repli (I15) : une préférence
        désignant un outil disparu du .ini retombe sur le défaut sans message.
        """
        choix = self.preferences.get("outil_par_phase") or {}
        return self.config.outil_choisi(phase, choix.get(phase.identifiant, ""))

    def _dossier_sortie(self, etude: Etude, outil: Outil) -> Path | None:
        """Sous-dossier de rangement de l'outil, créé au besoin, ou None.

        La création passe par hub_actions : seul module autorisé à écrire sur
        le disque (G2). Elle est nécessaire même quand SimulHub ne nomme pas
        le fichier lui-même — AnimToVTKHDF.bat refuse de travailler si son
        dossier de destination n'existe pas encore (code retour 3).
        """
        if not outil.sous_dossier_sortie:
            return None
        return assurer_sous_dossier(
            etude.chemin, outil.sous_dossier_sortie, self.config
        )

    def _destination(self, etude: Etude, outil: Outil, unite: Unite) -> Path | None:
        """Chemin du fichier à produire, ou None si l'outil le nomme lui-même.

        Le nom vient de l'UNITE, pas du fichier : en mode groupe c'est le nom
        de base de la série qui nomme le fichier unique produit, et non le
        premier pas de temps — sans quoi le VTKHDF d'un calcul « chute_1m »
        s'appellerait « chute_1mA001.vtkhdf ».
        """
        if outil.sortie not in (SORTIE_FLUX, SORTIE_ARGUMENT, SORTIE_VOISIN):
            return None
        dossier = self._dossier_sortie(etude, outil) or unite.dossier
        voisine = sortie_voisine(outil, unite.principal.chemin)
        if voisine is not None:              # nom choisi par l'outil, gardé tel quel
            return dossier / voisine.name
        # Mode fichier : on garde le nom complet de l'entrée, sans quoi 300
        # animations produiraient 300 fois le même nom de sortie.
        nom = unite.base if len(unite.fichiers) > 1 else unite.principal.chemin.stem
        return dossier / (nom + outil.extension_sortie)

    def _dossier_execution(self, etude: Etude, outil: Outil, unite: Unite) -> Path:
        """Répertoire courant du processus.

        Déterminant : OpenRADIOSS écrit ses résultats là où il tourne. Un outil
        qui range ses sorties à part SANS que SimulHub nomme le fichier — donc
        sortie = fichier — est exécuté directement dans le dossier cible, seul
        moyen d'y faire atterrir le résultat sans déplacer un fichier après
        coup. th_to_csv ignore le dossier courant : il est en sortie « voisin ».

        Dans tous les autres cas on tourne dans le dossier des ENTREES : le
        chemin de sortie est alors explicite, et rester près des entrées
        raccourcit les chemins relatifs que certaines enveloppes affichent.
        """
        if outil.sortie == SORTIE_FICHIER and outil.sous_dossier_sortie:
            cible = self._dossier_sortie(etude, outil)
            if cible is not None:
                return cible
        return unite.dossier

    # --- gestion des travaux concurrents (G8) --------------------------------

    def travail_de(self, chemin_etude: Path) -> TravailEnCours | None:
        """Travail EN COURS sur cette étude, ou None.

        Un travail terminé dont l'onglet reste ouvert n'occupe plus l'étude.
        """
        travail = self.travaux.get(str(chemin_etude))
        return travail if travail is not None and travail.en_cours() else None

    def travaux_actifs(self) -> list[TravailEnCours]:
        return [trav for trav in self.travaux.values() if trav.en_cours()]

    def _place_disponible(self, chemin_etude: Path) -> bool:
        """Vérifie les deux règles de G8 avant d'accepter un nouveau travail."""
        if self.travail_de(chemin_etude) is not None:
            self._erreur(
                tr("Cette étude travaille déjà"),
                tr("Un traitement est en cours sur cette étude. Attendez sa fin ou "
                   "arrêtez-le.\n\nDeux traitements simultanés sur la même étude "
                   "s'écraseraient mutuellement leurs fichiers."),
            )
            return False
        limite = int(self.preferences.get("etudes_simultanees"))
        actifs = self.travaux_actifs()
        if len(actifs) >= limite:
            noms = ", ".join(trav.nom_etude for trav in actifs)
            self._erreur(
                tr("Trop de traitements en parallèle"),
                tr("{n} étude(s) travaillent déjà : {noms}.\n\n"
                   "La limite est de {limite}, modifiable dans les réglages. "
                   "Au-delà, le disque devient le facteur limitant et tout "
                   "ralentit au lieu d'accélérer.").format(n=len(actifs), noms=noms, limite=limite),
            )
            return False
        return True

    def _ouvrir_travail(self, chemin_etude: Path, nom_etude: str, libelle: str,
                        phase=None) -> TravailEnCours:
        """Crée un travail, son onglet, et l'affiche."""
        ancien = self.travaux.pop(str(chemin_etude), None)
        if ancien is not None:
            index = self.onglets_travaux.indexOf(ancien.panneau)
            if index >= 0:
                self.onglets_travaux.removeTab(index)
            ancien.panneau.deleteLater()

        travail = TravailEnCours(
            chemin_etude, nom_etude, libelle, phase,
            lignes_max=int(self.preferences.get("lignes_max_sortie")),
        )
        travail.panneau.bouton_arreter.clicked.connect(
            lambda _=False, trav=travail: self._arreter_travail(trav)
        )
        travail.panneau.bouton_arreter.setEnabled(True)
        self.travaux[str(chemin_etude)] = travail
        index = self.onglets_travaux.addTab(travail.panneau, travail.titre_onglet)
        self.onglets_travaux.setCurrentIndex(index)
        # G16 (6.0) : lancer ne change PAS de page. Le bandeau de la page
        # Études montre le traitement, le rail compte les travaux actifs.
        self._actualiser_rail()
        self._rafraichir_moniteur()
        return travail

    def _arreter_travail(self, travail: TravailEnCours) -> None:
        if travail.en_cours():
            travail.panneau.ajouter(tr("\n--- Arrêt demandé… ---"))
            travail.file_enchainement = []
            travail.arreter()

    def _arreter_par_identifiant(self, identifiant: str) -> None:
        """Arrêt demandé depuis le moniteur réduit.

        Le moniteur ne connaît que des chaînes (M6) : c'est ici qu'on retrouve
        le travail correspondant. Un identifiant inconnu est ignoré en
        silence — le travail a pu se terminer entre l'affichage du bouton et
        le clic.
        """
        travail = self.travaux.get(identifiant)
        if travail is not None:
            self._arreter_travail(travail)
            self._rafraichir_moniteur()

    # --- mode réduit (G19, G20) ----------------------------------------------

    def _etats_moniteur(self) -> list[EtatTravail]:
        """Instantané de tous les travaux, pour le moniteur.

        Les travaux ACTIFS d'abord : c'est ce qu'on vient regarder. Les
        travaux terminés dont l'onglet reste ouvert sont conservés en dessous,
        pour lire leur compte rendu sans quitter le mode réduit.

        Le texte d'avancement est celui de l'étiquette du panneau, déjà
        composé par _demarrer_lot, _progression et _lot_termine. Le recomposer
        ici donnerait deux versions de la même phrase, qui finiraient par ne
        plus dire la même chose (voir EtatTravail.etat).
        """
        travaux = sorted(
            self.travaux.values(),
            key=lambda trav: (not trav.en_cours(), trav.nom_etude.lower()),
        )
        return [
            EtatTravail(
                identifiant=str(travail.chemin_etude),
                nom_etude=travail.nom_etude,
                etat=travail.panneau.etiquette.text(),
                actif=travail.en_cours(),
                derniere_ligne=travail.derniere_ligne,
                debut=travail.debut,
                fin=travail.fin,
            )
            for travail in travaux
        ]

    def _rafraichir_moniteur(self) -> None:
        """Pousse l'état courant vers le moniteur, s'il est ouvert.

        Appelée à chaque événement venant des fils. Sans ouverture du mode
        réduit, elle ne fait rien : c'est volontaire, pour que les points
        d'appel n'aient pas à tester le mode partout.
        """
        etats = self._etats_moniteur()
        # Le bandeau de la page Études reçoit les mêmes instantanés (même
        # phrase d'avancement partout).
        self.bandeau.mettre_a_jour(etats)
        if self.moniteur is not None:
            self.moniteur.mettre_a_jour(etats)

    def reduire(self) -> None:
        """Masque la fenêtre principale et ouvre le moniteur (G19).

        `hide()` et non `close()` : fermer passerait par closeEvent, donc par
        la question « quitter quand même ? », et un oui de trop interromprait
        un calcul de plusieurs heures.
        """
        if self.moniteur is None:
            self.moniteur = MoniteurReduit(
                au_dessus=bool(self.preferences.get("moniteur_au_dessus"))
            )
            self.moniteur.arret_demande.connect(self._arreter_par_identifiant)
            self.moniteur.restauration_demandee.connect(self.restaurer)
        self._rafraichir_moniteur()
        self.moniteur.show()
        self.moniteur.raise_()
        self.hide()

    def restaurer(self) -> None:
        """Referme le moniteur et remontre la fenêtre principale.

        Idempotente : elle est appelée aussi bien par le bouton « Revenir »
        que par la fermeture du moniteur (M4) et par _reveler (G20), et ces
        chemins peuvent se croiser.
        """
        moniteur, self.moniteur = self.moniteur, None
        if moniteur is not None:
            # Le signal de fermeture rappellerait cette méthode : on le coupe
            # avant, sinon restaurer() se rappelle elle-même.
            try:
                moniteur.restauration_demandee.disconnect(self.restaurer)
            except (RuntimeError, TypeError):
                pass
            moniteur.close()
            moniteur.deleteLater()
        self.show()
        self.raise_()
        self.activateWindow()
        if moniteur is not None and self.pages.currentIndex() == self.PAGE_ETUDES:
            self.demander_scan(acces=True)                              # G38

    def _reveler(self) -> None:
        """Restaure la fenêtre avant toute question posée à l'utilisateur (G20).

        Sans cela, une boîte modale s'ouvrirait en mode réduit, parentée à une
        fenêtre masquée, souvent derrière une autre application.
        """
        if self.moniteur is not None:
            self.restaurer()

    def _fermer_onglet(self, index: int) -> None:
        """Ferme un onglet, en refusant de fermer un travail qui tourne."""
        panneau = self.onglets_travaux.widget(index)
        for cle, travail in list(self.travaux.items()):
            if travail.panneau is not panneau:
                continue
            if travail.en_cours():
                self._erreur(
                    tr("Traitement en cours"),
                    tr("Arrêtez ce traitement avant de fermer son onglet."),
                )
                return
            self.travaux.pop(cle, None)
        self.onglets_travaux.removeTab(index)
        panneau.deleteLater()
        self._actualiser_rail()

    def _etude_par_chemin(self, chemin: Path) -> Etude | None:
        """Retrouve une étude après un rescan, à partir de son chemin.

        Indispensable depuis que plusieurs travaux coexistent : « l'étude
        courante » est celle qu'on regarde, pas celle du travail qui se termine.
        """
        cible = str(chemin)
        for projet in self.projets:
            for etude in projet.etudes:
                if str(etude.chemin) == cible:
                    return etude
        return None

    def _rafraichir_boutons(self) -> None:
        """Active ou non le lancement selon l'état de l'étude AFFICHEE (G8).

        Une étude occupée voit son bouton verrouillé ; les autres restent
        utilisables, y compris pendant qu'une étude calcule. C'est tout
        l'intérêt de la concurrence. Met aussi à jour les compteurs du rail.
        """
        self._actualiser_rail()
        if self.etude_courante is not None:
            self.vue.definir_disponibilite(self._disponible())

    # --- lancement d'un outil de phase (G8, G9) ------------------------------

    def lancer_phase(self, phase, contenu: ContenuPhase) -> None:
        """Lance l'outil déclaré par une phase sur TOUS ses fichiers d'entrée.

        Un seul fichier pour le starter, plusieurs centaines pour la conversion
        des animations : même mécanique, exécutée séquentiellement ou en
        parallèle selon ce que la phase autorise.
        """
        if self.etude_courante is None or not contenu.entrees:
            return
        etude = self.etude_courante
        if not self._place_disponible(etude.chemin):
            return

        outil = self._outil_de(phase)
        if outil is None:
            self._erreur(tr("Outil introuvable"),
                         tr("L'outil « {outil} » n'est pas déclaré.").format(outil=phase.outil))
            return

        # --- ce qui serait remplacé -------------------------------------------
        # Les unités sont constituées AVANT la question de l'écrasement : en
        # mode groupe, 300 animations ne menacent qu'un seul fichier, et
        # annoncer 300 remplacements serait faux.
        try:
            unites_entree = constituer_unites(contenu.entrees, outil.entree)
            destinations = [
                d for d in (self._destination(etude, outil, u) for u in unites_entree)
                if d is not None
            ]
        except (ErreurSimulHub, ValueError) as erreur:  # G3
            self._erreur(tr("Préparation impossible"), str(erreur))
            return

        # Deux sources se recoupent : les sorties déjà repérées par le scan et
        # les fichiers que la redirection va créer. On déduplique par CHEMIN
        # RESOLU, sans quoi le décompte annoncé serait doublé.
        menaces: dict[Path, str] = {}
        for fichier in contenu.sorties:
            if fichier.chemin.exists():
                menaces[fichier.chemin.resolve()] = fichier.nom_affiche
        for destination in destinations:
            if destination.exists():
                menaces.setdefault(destination.resolve(), destination.name)
        existantes = sorted(menaces.values())

        if existantes and not self._confirmer_ecrasement(phase, existantes):
            return

        # G13 : la confirmation doit parvenir à l'outil, qui protège parfois
        # lui-même ses sorties.
        supplement = decouper(outil.option_ecrasement) if (
            existantes and outil.option_ecrasement) else []

        try:
            unites = self._preparer_unites(etude, phase, outil, contenu, supplement)
            environnement = construire_environnement(
                self.config.environnement_de(outil)
            )
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Préparation impossible"), str(erreur))
            return

        self._demarrer_lot(etude, phase, unites, environnement)

    def _preparer_unites(self, etude: Etude, phase, outil, contenu: ContenuPhase,
                         supplement: list[str] | None = None) -> list[Travail]:
        """Construit un Travail par exécution, à partir du .ini seul (G1).

        Une exécution par fichier, ou une par série temporelle, selon le mode
        d'entrée déclaré par l'OUTIL (I15). Le découpage lui-même vient du
        cœur : c'est là qu'il est testé, tri des pas de temps compris (I16).

        `fichier_sortie` n'est renseigné QUE pour une sortie « flux » : c'est
        la redirection de la sortie standard. Pour une sortie « argument », le
        chemin part dans la ligne de commande et le processus écrit lui-même —
        renseigner les deux ferait écrire le fichier deux fois, une fois par
        l'outil et une fois par la redirection, la seconde écrasant la
        première par un flux vide.
        """
        supplement = supplement or []
        travaux: list[Travail] = []
        for unite in constituer_unites(contenu.entrees, outil.entree):
            destination = self._destination(etude, outil, unite)
            travaux.append(Travail(
                arguments=decouper(resoudre(
                    outil.commande,
                    variables_pour_unite(unite, etude.chemin, self.config, destination),
                )) + supplement,
                dossier_travail=self._dossier_execution(etude, outil, unite),
                libelle=unite.libelle,
                fichier_sortie=destination if outil.sortie == SORTIE_FLUX else None,
                a_ranger=((sortie_voisine(outil, unite.principal.chemin), destination)
                          if outil.sortie == SORTIE_VOISIN else None),
            ))
        return travaux

    def _demarrer_lot(self, etude: Etude, phase, unites: list[Travail],
                      environnement: dict | None,
                      travail: TravailEnCours | None = None) -> None:
        """Découpe le lot en fils et démarre le travail.

        `travail` est fourni lors d'un enchaînement : on réutilise alors le même
        onglet, l'enchaînement étant la suite d'un même geste.
        """
        total = len(unites)
        for numero, unite in enumerate(unites, start=1):
            unite.numero = numero
            unite.total = total

        # I15 : « parallelisable » est porté par l'OUTIL depuis la version 4.0.
        # anim_to_vtk legacy l'autorise (une exécution par fichier, chacune
        # indépendante) ; le convertisseur VTKHDF n'a qu'une exécution, la
        # question ne se pose pas.
        outil = self._outil_de(phase) if phase is not None else None
        souhaite = int(self.preferences.get("conversions_paralleles"))
        parallelisable = outil is not None and outil.parallelisable
        fils = max(1, min(souhaite, total) if parallelisable else 1)

        if travail is None:
            travail = self._ouvrir_travail(etude.chemin, etude.nom,
                                           phase.libelle, phase)
        else:
            travail.phase = phase
            travail.libelle = phase.libelle
            index = self.onglets_travaux.indexOf(travail.panneau)
            if index >= 0:
                self.onglets_travaux.setTabText(index, travail.titre_onglet)
            travail.panneau.bouton_arreter.setEnabled(True)
        travail.faits = 0
        travail.total = total
        travail.code = 0
        travail.message = ""
        travail.taches = []
        # Un enchaînement réutilise le même travail : sans cette remise à
        # zéro, le moniteur figerait la durée sur la fin de la phase
        # précédente et la phase suivante paraîtrait instantanée.
        travail.fin = 0.0

        suffixe = tr(" ({fils} en parallèle)").format(fils=fils) if fils > 1 else ""
        travail.panneau.etiquette.setText(
            tr("{libelle} — en cours…").format(libelle=phase.libelle) if total == 1
            else f"{phase.libelle} — 0 / {total}{suffixe}"
        )

        # Tourniquet plutôt que tranches contiguës : si les derniers fichiers
        # sont plus gros, une tranche contiguë donnerait un fil beaucoup plus
        # long que les autres et le lot durerait aussi longtemps que lui.
        paquets: list[list[Travail]] = [[] for _ in range(fils)]
        for index, unite in enumerate(unites):
            paquets[index % fils].append(unite)

        for paquet in paquets:
            if not paquet:
                continue
            tache = TacheOutil(paquet, environnement, self.config)
            tache.ligne_recue.connect(
                lambda ligne, trav=travail: self._ligne_recue(trav, ligne)
            )
            tache.progression.connect(
                lambda _numero, total_, trav=travail: self._progression(trav, total_)
            )
            tache.terminee.connect(
                lambda code, message, trav=travail: self._tache_terminee(
                    trav, code, message
                )
            )
            travail.taches.append(tache)

        # Compté explicitement, et non déduit de isRunning() : deux fils qui se
        # terminent en même temps franchiraient tous deux le contrôle et la fin
        # de lot serait traitée deux fois.
        travail.fils_restants = len(travail.taches)
        travail.actif = True
        self._rafraichir_boutons()
        # Le travail n'est « actif » qu'à partir d'ici : bandeau et moniteur
        # doivent le savoir maintenant, pas à la première ligne de sortie.
        self._rafraichir_moniteur()
        self._actualiser_element_arbre(etude.chemin)
        for tache in travail.taches:
            tache.start()

    def _confirmer_ecrasement(self, phase, noms: list[str]) -> bool:
        """Affiche ce qui sera remplacé et demande confirmation.

        Sur un lot, la liste peut compter des centaines d'entrées : on en montre
        quelques-unes et on annonce le reste, sinon on ne lit plus rien.
        """
        apercu = noms[:8]
        liste = "\n".join(f"  • {nom}" for nom in apercu)
        if len(noms) > len(apercu):
            liste += tr("\n  … et {valeur} autre(s)").format(valeur=len(noms) - len(apercu))
        reponse = QMessageBox.question(
            self,
            tr("Des résultats existent déjà"),
            tr("Relancer « {libelle} » remplacera {n} fichier(s) :"
               "\n\n{liste}\n\nContinuer ?").format(libelle=phase.libelle, n=len(noms), liste=liste),
            QMessageBox.Yes | QMessageBox.No,
        )
        return reponse == QMessageBox.Yes

    def _progression(self, travail: TravailEnCours, total: int) -> None:
        """Compte les fichiers terminés d'un travail, tous fils confondus.

        On compte les événements reçus plutôt que d'afficher le numéro reçu :
        en parallèle les numéros n'arrivent pas dans l'ordre et l'affichage
        reculerait par moments.
        """
        travail.faits += 1
        if total > 1:
            fils = len(travail.taches)
            suffixe = tr(" ({fils} en parallèle)").format(fils=fils) if fils > 1 else ""
            travail.panneau.etiquette.setText(
                f"{travail.libelle} — {travail.faits} / {total}{suffixe}"
            )
        self._rafraichir_moniteur()

    def _ligne_recue(self, travail: TravailEnCours, ligne: str) -> None:
        """Une ligne de sortie : au journal du travail, puis au moniteur.

        Le moniteur n'affiche que la DERNIERE ligne : la mettre à jour à
        chaque ligne reçue est le seul moyen qu'elle soit à jour, mais c'est
        aussi le point le plus sollicité du mode réduit. On s'en tient donc à
        deux affectations de texte, sans reconstruire quoi que ce soit
        (voir MoniteurReduit.mettre_a_jour).
        """
        travail.panneau.ajouter(ligne)
        travail.derniere_ligne = ligne
        self._rafraichir_moniteur()

    def _tache_terminee(self, travail: TravailEnCours, code: int,
                        message: str) -> None:
        """Fin d'UN fil. Le lot n'est terminé que quand tous le sont.

        Le premier échec arrête les autres fils du MEME travail (G10) ; les
        travaux des autres études ne sont pas touchés.
        """
        if code != 0 and travail.code == 0:
            travail.code = code
            travail.message = message
            for tache in travail.taches:
                tache.arreter()
        travail.fils_restants -= 1
        if travail.fils_restants > 0:
            return
        self._lot_termine(travail)

    def _lot_termine(self, travail: TravailEnCours) -> None:
        """Compte rendu, rescan, statut, ouverture des sorties, enchaînement."""
        code, message = travail.code, travail.message
        phase = travail.phase
        travail.actif = False
        travail.fin = time.monotonic()
        travail.panneau.bouton_arreter.setEnabled(False)
        libelle = phase.libelle if phase is not None else travail.libelle

        if code != 0:
            travail.file_enchainement = []  # G11
        if message:
            travail.panneau.etiquette.setText(tr("{libelle} — échec").format(libelle=libelle))
            self._erreur(tr("{nom_etude} : lancement impossible").format(nom_etude=travail.nom_etude), message)
        elif code == -2:
            travail.panneau.etiquette.setText(tr("{libelle} — interrompu").format(libelle=libelle))
        elif code == 0:
            travail.panneau.etiquette.setText(tr("{libelle} — terminé").format(libelle=libelle))
        else:
            # Les enveloppes de ce projet publient leurs codes de retour dans
            # le .ini (I15). Sans cette table, l'utilisateur voit « code 20 »
            # et n'a aucune piste ; avec elle, il lit que le convertisseur
            # n'est pas installé.
            outil = self._outil_de(phase) if phase is not None else None
            explication = outil.message_du_code(code) if outil is not None else ""
            travail.panneau.etiquette.setText(
                tr("{libelle} — échec ({explication})").format(libelle=libelle, explication=explication) if explication
                else tr("{libelle} — code de retour {code}").format(libelle=libelle, code=code)
            )
            detail = f" {explication}." if explication else ""
            travail.panneau.ajouter(
                tr("\n--- Le processus s'est terminé avec le code {code}.{detail} ---").format(code=code, detail=detail)
            )

        # Le moniteur montre le compte rendu AVANT le rescan : celui-ci peut
        # durer plusieurs secondes sur une grande racine, pendant lesquelles
        # le mode réduit afficherait encore « en cours… ».
        self._rafraichir_moniteur()

        # Le disque a changé : on rescanne pour que l'affichage corresponde.
        self.rafraichir()

        if phase is None or code != 0 or message:
            self._rafraichir_boutons()
            return

        # Sur succès, la phase passe à « fait ». C'est une déclaration, mais
        # elle vient d'une action explicite de l'utilisateur. Aucun
        # commentaire n'est ajouté ici (G22).
        self._enregistrer_statut_de(travail.chemin_etude, phase.identifiant,
                                    STATUT_FAIT)

        if getattr(phase, "ouvrir_sortie", False):
            etude = self._etude_par_chemin(travail.chemin_etude)
            contenu = (etude.contenu_par_phase(self.config).get(phase.identifiant)
                       if etude else None)
            for fichier in (contenu.sorties if contenu else []):
                self.ouvrir(fichier, None, dossier_etude=travail.chemin_etude)

        if travail.file_enchainement:
            self._lancer_suivante_de_la_file(travail)
        else:
            self._proposer_enchainement(travail, phase)
        self._rafraichir_boutons()

    def _proposer_enchainement(self, travail: TravailEnCours, phase) -> None:
        """Lance ou propose les phases déclarées dans `enchainer` (G11).

        La préférence « conversion_automatique » décide entre les deux.
        """
        etude = self._etude_par_chemin(travail.chemin_etude)
        if etude is None:
            return
        suivantes = [
            self.config.phase(identifiant)
            for identifiant in getattr(phase, "enchainer", ())
        ]
        suivantes = [p for p in suivantes if p is not None and p.outil]
        if not suivantes:
            return

        par_phase = etude.contenu_par_phase(self.config)
        suivantes = [
            p for p in suivantes
            if par_phase.get(p.identifiant) and par_phase[p.identifiant].entrees
        ]
        if not suivantes:
            return

        if not self.preferences.get("conversion_automatique"):
            noms = "\n".join(
                tr("  • {libelle} ({n} fichier(s))").format(libelle=p.libelle, n=len(par_phase[p.identifiant].entrees))
                for p in suivantes
            )
            self._reveler()  # G20 : ne jamais questionner fenêtre masquée
            reponse = QMessageBox.question(
                self,
                tr("Convertir les résultats ?"),
                tr("{nom_etude} : « {libelle} » s'est terminé.\n\n"
                   "Enchaîner :\n{noms}\n\n"
                   "(Ce choix peut devenir automatique dans les réglages.)").format(nom_etude=travail.nom_etude, libelle=phase.libelle, noms=noms),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reponse != QMessageBox.Yes:
                return

        travail.file_enchainement = suivantes
        self._lancer_suivante_de_la_file(travail)

    def _lancer_suivante_de_la_file(self, travail: TravailEnCours) -> None:
        """Dépile et lance la prochaine phase enchaînée, dans le MEME onglet.

        Réutiliser l'onglet est volontaire : l'enchaînement est la suite d'un
        même geste, et l'étude reste occupée du début à la fin.
        """
        etude = self._etude_par_chemin(travail.chemin_etude)
        if etude is None:
            travail.file_enchainement = []
            return
        while travail.file_enchainement:
            phase = travail.file_enchainement.pop(0)
            contenu = etude.contenu_par_phase(self.config).get(phase.identifiant)
            outil = self._outil_de(phase)
            if contenu is None or not contenu.entrees or outil is None:
                continue
            try:
                unites = self._preparer_unites(etude, phase, outil, contenu)
                environnement = construire_environnement(
                    self.config.environnement_de(outil)
                )
            except ErreurSimulHub as erreur:  # G3
                self._erreur(tr("Enchaînement impossible"), str(erreur))
                return
            self._demarrer_lot(etude, phase, unites, environnement, travail=travail)
            return

    def _enregistrer_statut_de(self, chemin_etude: Path, identifiant_phase: str,
                               statut: str) -> None:
        """Enregistre un statut pour une étude pas forcément affichée.

        Depuis que plusieurs travaux coexistent, `etat_courant` désigne l'étude
        qu'on REGARDE, pas celle qui vient de finir : il faut donc relire l'état
        de la bonne étude sur le disque.
        """
        try:
            etat = lire_etat(chemin_etude, self.config)
            etat.definir(identifiant_phase, statut)
            ecrire_etat(etat)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Enregistrement de l'avancement impossible"), str(erreur))
            return
        # Si c'est l'étude affichée, la vue doit suivre ; sinon, sa ligne
        # dans la liste.
        if (self.etude_courante is not None
                and self.etude_courante.chemin == chemin_etude):
            self._reafficher_etude()
        else:
            self._actualiser_element_arbre(chemin_etude)

    def nouveau_projet(self) -> None:
        nom, valide = QInputDialog.getText(self, tr("Nouveau projet"), tr("Nom du projet :"))
        if not valide:
            return
        try:
            chemin = creer_projet(nom, self.config)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Création du projet impossible"), str(erreur))
            return
        self.chemin_selectionne = chemin
        self.rafraichir()
        self.statusBar().showMessage(tr("Projet créé : {chemin}").format(chemin=chemin))

    def nouvelle_etude(self) -> None:
        type_objet, objet = self._objet_selectionne()
        if type_objet != "projet" or objet is None:
            self._erreur(
                tr("Aucun projet sélectionné"),
                tr("Sélectionnez d'abord un projet dans l'arbre de gauche."),
            )
            return
        nom, valide = QInputDialog.getText(
            self, tr("Nouvelle étude"), tr("Nom de l'étude dans « {nom} » :").format(nom=objet.nom)
        )
        if not valide:
            return
        try:
            chemin = creer_etude(nom, objet.chemin, self.config)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Création de l'étude impossible"), str(erreur))
            return
        self.chemin_selectionne = chemin
        self.rafraichir()
        self.statusBar().showMessage(tr("Étude créée : {chemin}").format(chemin=chemin))

    def importer(self) -> None:
        """Copie un fichier dans l'étude ou le projet sélectionné.

        Le sous-dossier de destination est demandé quand l'étude en possède :
        hub_actions refuse de créer un dossier à l'occasion d'une copie, donc
        on ne propose que ceux qui existent déjà.
        """
        type_objet, objet = self._objet_selectionne()
        if objet is None:
            return

        source, _ = QFileDialog.getOpenFileName(
            self, tr("Fichier à importer"), "", tr("Tous les fichiers (*.*)")
        )
        if not source:
            return

        sous_dossier = ""
        if type_objet == "etude":
            existants = sorted(
                d.name for d in Path(objet.chemin).iterdir()
                if d.is_dir() and not d.name.startswith(self.config.prefixe_ignore)
            )
            if existants:
                choix, valide = QInputDialog.getItem(
                    self,
                    tr("Destination"),
                    tr("Sous-dossier de l'étude :"),
                    [tr("(à la racine de l'étude)")] + existants,
                    0,
                    False,
                )
                if not valide:
                    return
                sous_dossier = "" if choix.startswith("(") else choix

        try:
            destination = importer_fichier(
                Path(source), objet.chemin, self.config, sous_dossier=sous_dossier
            )
        except ErreurSimulHub as erreur:  # G3 — dont A2, aucun écrasement
            self._erreur(tr("Import impossible"), str(erreur))
            return
        self.rafraichir()
        self.statusBar().showMessage(tr("Importé : {destination}").format(destination=destination))

    def _bruts_convertis(self) -> list[Fichier]:
        """Fichiers d'entrée dont la sortie convertie existe DEJA sur le disque.

        Ce sont les seuls candidats légitimes à l'archivage-purge : ils pèsent
        lourd et se régénèrent à partir du calcul. La vérification se fait
        fichier par fichier — qu'une phase ait « des sorties » ne dit pas que
        CETTE animation-là a été convertie.
        """
        if self.etude_courante is None:
            return []
        etude = self.etude_courante
        par_phase = etude.contenu_par_phase(self.config)
        candidats: list[Fichier] = []
        for phase in self.config.phases:
            outil = self._outil_de(phase)
            # Seules les sorties NOMMEES par SimulHub permettent de dire si
            # CETTE entrée-là a été convertie : quand l'outil nomme son fichier
            # lui-même, on ne sait pas quoi chercher.
            if outil is None or outil.sortie not in (SORTIE_FLUX, SORTIE_ARGUMENT):
                continue
            contenu = par_phase.get(phase.identifiant)
            if contenu is None:
                continue
            try:
                unites = constituer_unites(contenu.entrees, outil.entree)
            except ValueError:
                continue
            for unite in unites:
                try:
                    destination = self._destination(etude, outil, unite)
                except ErreurSimulHub:
                    continue
                # En mode groupe, l'existence du fichier unique rend TOUTE la
                # série archivable : c'est bien elle qui a été convertie.
                if destination is not None and destination.exists():
                    candidats.extend(unite.fichiers)
        return candidats

    def _demarrer_operation(self, etude: Etude, libelle: str, operation, apres,
                            annulable: bool = False) -> None:
        """Exécute une opération sur fichiers comme un travail à part entière.

        Elle occupe donc son étude et compte dans le plafond d'études
        simultanées, exactement comme un calcul (G8, G17). C'est ce qui permet
        d'archiver une étude pendant qu'une autre calcule.

        Args:
            etude     : étude concernée, occupée pendant toute l'opération.
            libelle   : texte de l'onglet et de l'étiquette.
            operation : fonction recevant `sur_avancement` et rendant un résultat.
            apres     : appelée avec (travail, résultat) en cas de succès.
            annulable : autorise le bouton Arrêter. A ne pas activer pour une
                        opération qui laisserait un état à moitié fait.
        """
        if not self._place_disponible(etude.chemin):
            return
        travail = self._ouvrir_travail(etude.chemin, etude.nom, libelle)
        travail.apres = apres
        travail.panneau.bouton_arreter.setEnabled(annulable)
        travail.panneau.etiquette.setText(tr("{libelle} — préparation…").format(libelle=libelle))

        tache = TacheFichiers(operation, libelle, annulable)
        tache.progression.connect(
            lambda fait, total, trav=travail: self._avancement_operation(
                trav, fait, total
            )
        )
        tache.terminee.connect(
            lambda resultat, erreur, trav=travail: self._operation_terminee(
                trav, resultat, erreur
            )
        )
        travail.tache_fichiers = tache
        travail.actif = True
        self._rafraichir_boutons()
        self._rafraichir_moniteur()   # voir _demarrer_lot
        tache.start()

    def _avancement_operation(self, travail: TravailEnCours, fait: int,
                              total: int) -> None:
        """Avancement d'une opération sur fichiers, écran et moniteur."""
        travail.panneau.etiquette.setText(
            tr("{libelle} — {fait} / {total} fichier(s)").format(libelle=travail.libelle, fait=fait, total=total)
        )
        self._rafraichir_moniteur()

    def _operation_terminee(self, travail: TravailEnCours, resultat,
                            erreur: str) -> None:
        """Fin d'une opération sur fichiers : compte rendu puis rescan."""
        travail.actif = False
        travail.fin = time.monotonic()
        travail.panneau.bouton_arreter.setEnabled(False)
        apres = travail.apres
        travail.apres = None
        if erreur:
            travail.panneau.etiquette.setText(tr("{libelle} — interrompu").format(libelle=travail.libelle))
            travail.panneau.ajouter(erreur)
            self._rafraichir_moniteur()
            self._erreur(tr("{nom_etude} : opération interrompue").format(nom_etude=travail.nom_etude), erreur)
            self.rafraichir()
            self._rafraichir_boutons()
            return
        self._rafraichir_moniteur()
        # Le disque a changé : on rescanne avant de rendre la main.
        self.rafraichir()
        if apres is not None:
            apres(travail, resultat)
        self._rafraichir_boutons()

    def _archives_de(self, etude: Etude) -> list[Path]:
        """Archives présentes dans le dossier _archives d'une étude.

        Le dossier commence par le préfixe d'exclusion : le scan ne le voit
        pas, il faut donc le lire directement. C'est une lecture, pas une
        écriture, donc elle a sa place ici.
        """
        dossier = etude.chemin / "_archives"
        if not dossier.is_dir():
            return []
        try:
            return sorted(dossier.glob("*.zip"))
        except OSError:
            return []

    def restaurer_une_archive(self) -> None:
        """Remet en place le contenu d'une archive de l'étude (A8, G15).

        L'inverse de l'archivage : c'est ce qui permet de garder les études
        terminées compressées et de ne déplier que celle sur laquelle on
        travaille.
        """
        if self.etude_courante is None:
            return
        archives = self._archives_de(self.etude_courante)
        if not archives:
            QMessageBox.information(
                self, tr("Aucune archive"),
                tr("Cette étude ne contient aucune archive à restaurer."),
            )
            return

        libelles = []
        for archive in archives:
            try:
                nombre = len(contenu_archive(archive))
            except ErreurSimulHub:
                nombre = 0
            libelles.append(
                tr("{name} — {nombre} fichier(s), "
                   "{taille} compressés").format(name=archive.name, nombre=nombre, taille=format_taille(archive.stat().st_size))
            )
        choix, valide = QInputDialog.getItem(
            self, tr("Restaurer une archive"), tr("Archive à restaurer :"),
            libelles, 0, False,
        )
        if not valide:
            return
        archive = archives[libelles.index(choix)]

        try:
            contenu = contenu_archive(archive)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Archive illisible"), str(erreur))
            return
        poids = sum(taille for _, taille in contenu)

        reponse = QMessageBox.question(
            self, tr("Restaurer l'archive"),
            tr("{n} fichier(s) seront remis en place, "
               "{taille} sur le disque.\n\n"
               "Aucun fichier existant ne sera remplacé : en cas de conflit, "
               "rien ne sera restauré.\n\n"
               "Supprimer l'archive une fois la restauration vérifiée ?").format(n=len(contenu), taille=format_taille(poids)),
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
        )
        if reponse == QMessageBox.Cancel:
            return

        etude_chemin = self.etude_courante.chemin
        supprimer = reponse == QMessageBox.Yes

        def operation(sur_avancement):
            return restaurer_archive(
                archive, etude_chemin, supprimer_archive=supprimer,
                sur_avancement=sur_avancement,
            )

        def apres(travail, resultat):
            nombre, octets = resultat
            message = tr("{nombre} fichier(s) restaurés, {taille}.").format(nombre=nombre, taille=format_taille(octets))
            travail.panneau.etiquette.setText(tr("Restauration terminée"))
            travail.panneau.ajouter(message)
            self.statusBar().showMessage(message)

        # PAS annulable : une extraction interrompue laisserait des fichiers à
        # moitié restaurés, qui bloqueraient toute nouvelle tentative (A2).
        self._demarrer_operation(self.etude_courante, tr("Restauration"), operation,
                                 apres, annulable=False)

    def archiver_les_bruts(self) -> None:
        """Compresse les fichiers bruts déjà convertis, puis les supprime (G14).

        Seule action irréversible de SimulHub. Elle passe par hub_actions, qui
        relit l'archive et vérifie chaque fichier avant la moindre suppression
        (A7). Si quoi que ce soit cloche, rien n'est supprimé.
        """
        if self.etude_courante is None:
            return

        candidats = self._bruts_convertis()
        if not candidats:
            QMessageBox.information(
                self, tr("Rien à archiver"),
                tr("Aucun fichier brut n'a de version convertie sur le disque.\n\n"
                   "Convertissez d'abord les résultats : SimulHub n'archive que ce\n"
                   "qu'il peut retrouver ailleurs."),
            )
            return

        poids = sum(f.taille for f in candidats)
        horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
        try:
            dossier = assurer_sous_dossier(
                self.etude_courante.chemin, "_archives", self.config
            )
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Archivage impossible"), str(erreur))
            return
        archive = dossier / f"bruts_{horodatage}.zip"

        apercu = "\n".join(f"  • {f.nom_affiche}" for f in candidats[:8])
        if len(candidats) > 8:
            apercu += tr("\n  … et {valeur} autre(s)").format(valeur=len(candidats) - 8)
        reponse = QMessageBox.question(
            self,
            tr("Archiver puis supprimer les fichiers bruts"),
            tr("{n} fichier(s), {taille}, seront "
               "compressés puis SUPPRIMES du disque :\n\n{apercu}\n\n"
               "Archive : {archive}\n"
               "Elle reste dans l'étude et suit ses exports.\n\n"
               "La suppression n'a lieu qu'après relecture complète de l'archive. "
               "Continuer ?").format(n=len(candidats), taille=format_taille(poids), apercu=apercu, archive=archive),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,  # le bouton par défaut est « Non »
        )
        if reponse != QMessageBox.Yes:
            return

        chemins = [f.chemin for f in candidats]
        etude_chemin = self.etude_courante.chemin

        def operation(sur_avancement):
            return archiver_et_purger(
                chemins, archive, base=etude_chemin, sur_avancement=sur_avancement
            )

        def apres(travail, resultat):
            chemin, supprimes, liberes = resultat
            message = (
                tr("{supprimes} fichier(s) archivés et supprimés, "
                   "{taille} libérés. "
                   "Archive : {taille2}.").format(supprimes=supprimes, taille=format_taille(liberes), taille2=format_taille(chemin.stat().st_size))
            )
            travail.panneau.etiquette.setText(tr("Archivage terminé"))
            travail.panneau.ajouter(f"{message}\n{chemin}")
            self.statusBar().showMessage(message)

        # Annulable : la suppression n'a lieu qu'après vérification complète,
        # donc s'arrêter en route ne fait perdre que l'archive provisoire.
        self._demarrer_operation(self.etude_courante, tr("Archivage"), operation,
                                 apres, annulable=True)

    def exporter_etude_courante(self) -> None:
        """Archive l'étude sélectionnée, en proposant d'exclure les gros bruts.

        L'exclusion porte sur les fichiers d'entrée des phases de conversion :
        ce sont ceux qui pèsent le plus et qui se recalculent à partir du
        calcul. Rien n'est supprimé du disque, seulement omis de l'archive.
        """
        if self.etude_courante is None:
            return

        etude = self.etude_courante

        # Fichiers volumineux et reproductibles, même liste que pour l'archivage.
        candidats = self._bruts_convertis()
        poids_candidats = sum(f.taille for f in candidats)

        exclusions: set[Path] = set()
        if candidats:
            reponse = QMessageBox.question(
                self,
                tr("Exclure les fichiers bruts ?"),
                tr("L'étude pèse {taille}.\n\n"
                   "{n} fichier(s) bruts déjà convertis représentent "
                   "{taille2}. Ils se recalculent à partir "
                   "du calcul.\n\nLes exclure de l'archive ?").format(taille=format_taille(etude.taille), n=len(candidats), taille2=format_taille(poids_candidats)),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reponse == QMessageBox.Yes:
                exclusions = {f.chemin for f in candidats}

        propose = str(Path.home() / f"{etude.nom_projet}_{etude.nom}.zip")
        destination, _ = QFileDialog.getSaveFileName(
            self, tr("Enregistrer l'archive"), propose, tr("Archives (*.zip)")
        )
        if not destination:
            return

        etude_chemin = etude.chemin
        cible = Path(destination)

        def operation(sur_avancement):
            # QFileDialog confirme déjà le remplacement d'un fichier existant :
            # on transmet donc `ecraser`, sans quoi hub_actions refuserait.
            return exporter_etude(
                etude_chemin, cible, exclusions=exclusions, ecraser=True,
                sur_avancement=sur_avancement,
            )

        def apres(travail, resultat):
            chemin, nombre = resultat
            poids = format_taille(Path(chemin).stat().st_size)
            travail.panneau.etiquette.setText(
                tr("Export terminé — {nombre} fichier(s), {poids}").format(nombre=nombre, poids=poids)
            )
            travail.panneau.ajouter(tr("Archive créée : {chemin}\n{poids}").format(chemin=chemin, poids=poids))
            self.statusBar().showMessage(tr("Archive créée : {chemin}").format(chemin=chemin))

        # Annulable : l'archive est écrite sous un nom provisoire, une
        # interruption ne laisse donc rien d'exploitable mais rien d'abîmé.
        self._demarrer_operation(etude, tr("Export"), operation, apres, annulable=True)

    # --- lancements (délégués à hub_outils, G2) ------------------------------

    def ouvrir(self, fichier: Fichier, outil,
               dossier_etude: Path | None = None) -> None:
        """Ouvre un fichier avec l'outil demandé, ou celui de son étape.

        `dossier_etude` est explicite quand l'appel vient de la fin d'un
        travail : l'étude concernée n'est pas forcément celle qu'on regarde.
        """
        if outil is None:
            etape = self.config.etape(fichier.etape)
            identifiant = etape.outil_defaut if etape else ""
            outil = self.config.outils.get(identifiant)
        # I19 : un outil interne s'ouvre dans SimulHub, sans lancer de commande.
        if outil is not None and outil.interne == "courbes":
            self._ouvrir_dans_courbes([fichier.chemin])
            return
        if outil is not None and outil.interne == "vue3d":               # G28
            self.ouvrir_vue3d(fichier.chemin)
            return
        if dossier_etude is None:
            dossier_etude = (
                self.etude_courante.chemin if self.etude_courante
                else fichier.chemin.parent
            )
        try:
            commande = ouvrir_fichier(fichier, outil, dossier_etude, self.config)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Ouverture impossible"), str(erreur))
            return
        self.statusBar().showMessage(commande)

    def ouvrir_dossier_de(self, dossier: Path) -> None:
        try:
            ouvrir_dossier(dossier)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(tr("Ouverture du dossier impossible"), str(erreur))

    def ouvrir_dossier_courant(self) -> None:
        _, objet = self._objet_selectionne()
        if objet is not None:
            self.ouvrir_dossier_de(objet.chemin)

    # --- vue 3D (G28, VERSION 6.3) --------------------------------------------

    def ouvrir_vue3d(self, chemin: Path) -> None:
        """Ouvre un fichier dans la page Vue 3D et montre la page.

        La page affiche elle-même ses erreurs (VTK absent, fichier illisible) ;
        on ne change de page que si le fichier s'est ouvert.
        """
        # G34 : un modèle (.rad, .inp) va dans la page Modèle, le reste ici.
        if est_modele(chemin):
            if self.page_modele.ouvrir(chemin) is not None:
                self.montrer_page(self.PAGE_MODELE)
        elif self.page_vue3d.ouvrir(chemin) is not None:
            self.montrer_page(self.PAGE_VUE3D)

    # --- assistant de courbes (G24, VERSION 5.5) ------------------------------

    def _ouvrir_dans_courbes(self, chemins: list[Path]) -> None:
        """Ouvre des fichiers dans la page Courbes (outil interne, I19).

        C'est hub_courbes qui dit ce qui est un modèle et ce qui se trace (G1).
        """
        try:
            from coeur.hub_courbes import est_nom_de_modele, est_source_lisible
        except ImportError as erreur:
            self._erreur_courbes(erreur)
            return
        for modele in [c for c in chemins if est_nom_de_modele(c)]:
            self.ouvrir_assistant_courbes(modele=modele)
        sources = [c for c in chemins if not est_nom_de_modele(c) and est_source_lisible(c)]
        if sources:
            self.ouvrir_assistant_courbes(fichiers=sources)

    def _erreur_courbes(self, erreur: Exception) -> None:
        self._erreur(
            tr("Assistant de courbes indisponible"),
            tr("Une bibliothèque manque : {erreur}.\n\n"
               "Lancez Installer_dependances.bat (numpy, matplotlib, openpyxl).").format(erreur=erreur),
        )

    def choisir_modele_courbes(self) -> None:
        """Bouton « Ouvrir un modèle… » de la page Courbes."""
        depart = str(self.etude_courante.chemin) if self.etude_courante is not None else ""
        chemin, _ = QFileDialog.getOpenFileName(
            self, tr("Ouvrir un modèle de tracé"), depart, tr("Modèles de tracé (*.courbes.json)"))
        if chemin:
            self.ouvrir_assistant_courbes(modele=Path(chemin))

    def ouvrir_assistant_courbes(self, fichiers=(), modele=None):
        """Ouvre un tracé dans un sous-onglet de la page Courbes (G24, W5).

        Args:
            fichiers : sources à charger d'emblée (menu contextuel).
            modele   : modèle .courbes.json à ouvrir, ou None.

        Returns:
            L'assistant affiché, ou None si l'assistant est indisponible.

        Un modèle déjà ouvert n'est pas ouvert deux fois : son onglet est
        simplement affiché (deux onglets sur le même fichier s'écraseraient
        mutuellement à l'enregistrement). L'import est fait ICI : sans numpy
        ni matplotlib, SimulHub doit démarrer normalement.
        """
        try:
            from bureau.hub_gui_courbes import AssistantCourbes
        except ImportError as erreur:
            self._erreur_courbes(erreur)
            return None
        if modele is not None:
            cible = Path(modele).resolve()
            for assistant in self.assistants_courbes:
                if assistant.chemin_modele is not None and \
                        Path(assistant.chemin_modele).resolve() == cible:
                    self.onglets_courbes.setCurrentWidget(assistant)
                    self.montrer_page(self.PAGE_COURBES)
                    return assistant
        dossier = self.etude_courante.chemin if self.etude_courante is not None else None
        assistant = AssistantCourbes(dossier_depart=dossier, fichiers=list(fichiers),
                                     modele=modele, chemin_ini=self.config.chemin_ini)
        assistant.integrer()
        self.assistants_courbes.append(assistant)
        assistant.fermee.connect(lambda a=assistant: self._assistant_ferme(a))
        assistant.windowTitleChanged.connect(lambda _t, a=assistant: self._renommer_onglet(a))
        index = self.onglets_courbes.addTab(assistant, hub_theme.icone("courbes"),
                                            assistant.titre_court())
        self.onglets_courbes.setTabToolTip(index, str(assistant.chemin_modele or tr("Tracé non enregistré")))
        self.onglets_courbes.setCurrentIndex(index)
        self._actualiser_rail()
        self.montrer_page(self.PAGE_COURBES)
        return assistant

    def _renommer_onglet(self, assistant) -> None:
        """Le titre de l'assistant a changé (modèle enregistré, modifié)."""
        index = self.onglets_courbes.indexOf(assistant)
        if index >= 0:
            self.onglets_courbes.setTabText(index, assistant.titre_court())
            self.onglets_courbes.setTabToolTip(
                index, str(assistant.chemin_modele or tr("Tracé non enregistré")))

    def _fermer_onglet_courbes(self, index: int) -> None:
        """Croix d'un sous-onglet : l'assistant décide (proposition
        d'enregistrer) ; s'il accepte, `fermee` retire l'onglet."""
        assistant = self.onglets_courbes.widget(index)
        if assistant is not None:
            assistant.close()

    def _assistant_ferme(self, assistant) -> None:
        """Oublie un assistant refermé, et retire son onglet."""
        if assistant in self.assistants_courbes:
            self.assistants_courbes.remove(assistant)
        index = self.onglets_courbes.indexOf(assistant)
        if index >= 0:
            self.onglets_courbes.removeTab(index)
        assistant.deleteLater()
        self._actualiser_rail()

    # --- divers --------------------------------------------------------------

    def ouvrir_reglages(self) -> None:
        """Ouvre la boîte de réglages et recharge tout si le .ini a changé.

        Le rechargement est complet : les phases, les outils et les
        environnements sont reconstruits à partir du fichier, puis le disque
        est rescanné. C'est plus lent qu'une mise à jour partielle, mais on est
        certain que l'affichage correspond au fichier.
        """
        from bureau.hub_gui_reglages import FenetreReglages
        boite = FenetreReglages(self)
        if boite.exec() != QDialog.Accepted:
            return
        try:
            self.config = charger_configuration(self.config.chemin_ini)
        except ErreurSimulHub as erreur:  # G3
            self._erreur(
                tr("Configuration invalide"),
                tr("{erreur}\n\nUne copie de l'ancien fichier existe en "
                   ".sauvegarde à côté du .ini.").format(erreur=erreur),
            )
            return
        self._poser_regles_modele()                                     # G37
        self.rafraichir()
        self.statusBar().showMessage(tr("Réglages enregistrés."))

    def _poser_regles_modele(self) -> None:
        """G37 : extension et emplacement du fichier modèle SimulHub (I25)."""
        from coeur.hub_core import chemin_maillage_simulhub, chemin_modele_simulhub
        declarer_extension_modele(self.config.modele_extension)
        self.page_modele.regle_modele = lambda cao: chemin_modele_simulhub(self.config, cao)
        self.page_modele.regle_maillage = lambda modele: chemin_maillage_simulhub(self.config, modele)

    def closeEvent(self, evenement) -> None:  # noqa: N802 — nom imposé par Qt
        """Empêche de fermer la fenêtre pendant un calcul sans le dire.

        Fermer tuerait le fil d'exécution et laisserait le solveur orphelin,
        avec des fichiers de sortie incomplets.
        """
        # G24 : les assistants de courbes d'abord. Chacun peut proposer
        # d'enregistrer son modèle ; « Annuler » interrompt la fermeture.
        # Limite assumée : si l'on refuse ensuite de quitter à cause d'un
        # calcul en cours, les assistants sont déjà fermés (leurs modèles ont
        # été enregistrés ou abandonnés selon la réponse donnée).
        for assistant in list(self.assistants_courbes):
            if not assistant.close():
                evenement.ignore()
                return
        # U25 de hub_gui_vue3d : un onglet CAO modifié propose d'enregistrer
        # son fichier modèle ; « Annuler » interrompt la fermeture.
        if not self.page_modele.peut_tout_fermer():
            evenement.ignore()
            return
        actifs = self.travaux_actifs()
        if actifs:
            noms = ", ".join(trav.nom_etude for trav in actifs)
            reponse = QMessageBox.question(
                self,
                tr("Des traitements sont en cours"),
                tr("{n} traitement(s) en cours : {noms}.\n\n"
                   "Quitter va les interrompre et laisser des fichiers de sortie "
                   "incomplets.\n\nQuitter quand même ?").format(n=len(actifs), noms=noms),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reponse != QMessageBox.Yes:
                evenement.ignore()
                return
            # Un QThread détruit alors qu'il tourne encore fait planter
            # l'application : on demande l'arrêt de TOUS les travaux, puis on
            # les attend.
            for travail in actifs:
                travail.arreter()
            for travail in actifs:
                travail.attendre(10000)
        elif self.preferences.get("confirmer_fermeture"):
            reponse = QMessageBox.question(
                self, tr("Quitter SimulHub"), tr("Fermer SimulHub ?"),
                QMessageBox.Yes | QMessageBox.No,
            )
            if reponse != QMessageBox.Yes:
                evenement.ignore()
                return
        if self.moniteur is not None:
            moniteur, self.moniteur = self.moniteur, None
            moniteur.close()
        if self.tache_recherche_maj is not None:
            # G33 : un QThread détruit en cours de route fait planter Qt.
            self.tache_recherche_maj.wait(3000)
        # G38 : même précaution. Un scan ne s'interrompt pas ; il dure
        # d'ordinaire une fraction de seconde.
        self.minuteur_scan.stop()
        if self.tache_scan is not None:
            self.tache_scan.wait(5000)
        # G28 : les vues 3D en dernier, une fois la fermeture décidée.
        self.page_vue3d.fermer_tout()
        self.page_modele.fermer_tout()                                  # G34
        evenement.accept()
        # setQuitOnLastWindowClosed(False) est nécessaire au mode réduit (voir
        # principal) : Qt ne quitte donc plus de lui-même quand la dernière
        # fenêtre se ferme, et sans cet appel le processus resterait vivant,
        # invisible, avec ses fils.
        QApplication.quit()

    # --- mise à jour (G33) ---------------------------------------------------

    def quitter_pour_maj(self, arguments: list[str], dossier: Path) -> None:
        """Ferme SimulHub pour laisser maj_simulhub.py appliquer la mise à jour."""
        self.maj_a_lancer = (arguments, dossier)
        QTimer.singleShot(0, self._fermer_pour_maj)

    def _fermer_pour_maj(self) -> None:
        if not self.close():
            self.maj_a_lancer = None
            self.statusBar().showMessage(tr("Mise à jour annulée : SimulHub ne s'est pas fermé."))

    def verifier_maj_en_fond(self) -> None:
        """Recherche silencieuse d'une nouvelle version au démarrage (G33)."""
        if not self.config.maj_depot or not self.preferences.get("maj_verifier_au_demarrage"):
            return
        from coeur import hub_maj
        from bureau.hub_gui_reglages import TacheFond
        racine = Path(self.config.chemin_ini).parent
        depot, canal = self.config.maj_depot, self.config.maj_canal
        tache = TacheFond(lambda _a, _s: hub_maj.interroger(
            depot, canal, hub_maj.lire_installee(racine)), self)
        self.tache_recherche_maj = tache

        def fin(disponible, erreur: str) -> None:
            tache.wait()
            self.tache_recherche_maj = None
            if erreur or disponible is None or not disponible.plus_recente:
                return
            etiquette = QLabel(tr("Mise à jour disponible : {version} (Réglages > Mises à jour)").format(
                version=disponible.version))
            self.statusBar().addPermanentWidget(etiquette)
        tache.termine.connect(fin)
        tache.start()

    def _erreur(self, titre: str, message: str) -> None:
        """Présentation unique des erreurs (G3).

        Restaure d'abord la fenêtre si le mode réduit est actif (G20) : une
        boîte d'erreur seule à l'écran, sans la fenêtre à laquelle elle se
        rapporte, n'apprend pas grand-chose.
        """
        self._reveler()
        QMessageBox.warning(self, titre, message)


# =============================================================================
# Point d'entrée
# =============================================================================

def principal() -> int:
    """Charge la configuration et ouvre la fenêtre.

    Une configuration invalide est signalée dans une boîte de dialogue plutôt
    que dans une console : SimulHub est lancé par pythonw.exe, sans console
    visible, et l'erreur serait sinon perdue.
    """
    application = QApplication(sys.argv)
    # Sans cela, masquer la fenêtre principale pour passer en mode réduit
    # ferait quitter Qt dès que le moniteur se ferme — et emporterait les
    # calculs en cours. La sortie est donc explicite, dans closeEvent (G19).
    application.setQuitOnLastWindowClosed(False)
    # Racine de SimulHub = parent de bureau/ : hub_config.ini et le logo y
    # restent, et la variable {simulhub} se déduit de l'emplacement du .ini.
    dossier = Path(__file__).resolve().parents[1]
    chemin_ini = dossier / NOM_CONFIG
    # Thème du système d'abord : même la boîte « configuration invalide »
    # ci-dessous doit être lisible en thème sombre.
    hub_theme.appliquer(application, "systeme")
    logo = dossier / NOM_LOGO
    if logo.is_file():
        application.setWindowIcon(QIcon(str(logo)))
    # G29 : la langue est installée AVANT toute fenêtre, même la boîte
    # « configuration invalide » ci-dessous. Les préférences se lisent sans
    # le .ini (R6 : valeurs par défaut si le fichier est illisible), et
    # charger() ne lève jamais d'exception (LG2, LG5 de hub_langue).
    langue = lire_preferences(chemin_ini).get("langue")
    catalogue = hub_langue.charger(DOSSIER_LANGUES, DOMAINE_LANGUES, langue)
    hub_langue.installer(catalogue)
    try:
        config = charger_configuration(chemin_ini)
    except ErreurSimulHub as erreur:
        # I22 : l'erreur peut venir du fichier livré OU des réglages
        # personnels ; on nomme les deux quand le second existe.
        try:
            local = chemin_local_de(chemin_ini)
        except ErreurSimulHub:
            local = None
        a_corriger = (f"{local}\n{tr('ou')} {chemin_ini}"
                      if local is not None and local.is_file() else str(chemin_ini))
        QMessageBox.critical(
            None,
            tr("Configuration invalide"),
            tr("{erreur}\n\nCorrigez {chemin_ini} puis relancez SimulHub.").format(erreur=erreur, chemin_ini=a_corriger),
        )
        return 1
    # Préférence de l'utilisateur. Un fichier de préférences illisible donne
    # les valeurs par défaut (R6), donc « systeme » : rien ne peut échouer ici.
    hub_theme.appliquer(application, lire_preferences(chemin_ini).get("theme"))
    fenetre = FenetreSimulHub(config)
    fenetre.show()
    # LG5 : un catalogue absent ou abîmé laisse l'interface en français, mais
    # le dire (dans la barre d'état : rien n'empêche de travailler).
    if catalogue.messages:
        fenetre.statusBar().showMessage(" ; ".join(catalogue.messages))
    # G33 : compte rendu de la dernière mise à jour, une seule fois.
    from coeur import hub_maj
    resultat = hub_maj.lire_et_effacer_resultat(dossier)
    if resultat is not None:
        if resultat.ok:
            fenetre.statusBar().showMessage(resultat.message)
        else:
            QMessageBox.warning(fenetre, tr("Mise à jour"), resultat.message)
    fenetre.verifier_maj_en_fond()
    code = application.exec()
    if fenetre.maj_a_lancer is not None:
        arguments, racine = fenetre.maj_a_lancer
        try:
            lancer_programme(arguments, racine)
        except ErreurSimulHub as erreur:
            hub_maj.journaliser(racine, f"lancement de la mise à jour impossible : {erreur}")
    return code


if __name__ == "__main__":
    sys.exit(principal())
