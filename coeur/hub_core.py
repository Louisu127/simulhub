# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — hub_core.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 4.17
================================================================================

CE QUI CHANGE EN VERSION 4.17 — FICHIERS FACULTATIFS (2026-12-25)
-----------------------------------------------------------------
[mise_a_jour] facultatifs : fichiers de développement que ni l'installeur ni
une mise à jour n'ajoutent sur un poste. Lu ici, utilisé par hub_maj (MJ7).

CE QUI CHANGE EN VERSION 4.16 — SORTIE « VOISIN » (2026-12-25)
--------------------------------------------------------------
Quatrième mode de sortie d'un outil (I15). th_to_csv écrit son .csv à côté de
son entrée, quel que soit le dossier courant (constaté par Louis) : le
« sous_dossier_sortie » du .ini restait sans effet. sortie_voisine() donne le
nom du fichier que l'outil écrira ; hub_actions le range ensuite (A10).

CE QUI CHANGE EN VERSION 4.15 — SCAN AUTOMATIQUE (2026-12-24)
-------------------------------------------------------------
empreinte_scan : dit si deux scans montrent les mêmes fichiers, sans tenir
compte des tailles ni des dates. Sert au scan de fond de hub_gui (G38).

CE QUI CHANGE EN VERSION 4.14 — PROGRAMMES À TÉLÉCHARGER (2026-12-24)
---------------------------------------------------------------------
Sections [telechargement:<dossier>] : projet GitHub et nom du fichier à
télécharger pour un dossier de {outils} (Telechargement, I26). Le cœur lit et
vérifie ; c'est hub_telechargement qui télécharge.

CE QUI CHANGE EN VERSION 4.13 — MAILLAGE DU MAILLEUR (2026-12-19)
-----------------------------------------------------------------
[modele_simulhub] nom_maillage : nom du .inp écrit par le mailleur intégré,
à côté du fichier modèle (chemin_maillage_simulhub, I25).

CE QUI CHANGE EN VERSION 4.12 — FICHIER MODÈLE SIMULHUB (2026-12-19)
--------------------------------------------------------------------
Section [modele_simulhub] : extension du fichier modèle SimulHub (« à la
.pmx », chantier mailleur lot M2) et dossiers où le ranger. Le cœur lit,
vérifie et calcule le chemin (chemin_modele_simulhub, I25) ; il n'écrit
rien : c'est mailleur/hub_fichier_modele qui écrit.

CE QUI CHANGE EN VERSION 4.11 — PAGE D'UNE ÉTAPE (2026-12-17)
-------------------------------------------------------------
Clé optionnelle `page` d'une [etape:…] : la page de travail de SimulHub
bureau où ces fichiers sont proposés dans la barre d'étude (seconde refonte
graphique, A2). Valeurs : PAGES_ETAPE. Le cœur lit, vérifie, et trie les
fichiers d'une étude par page (Etude.fichiers_pour_page) ; l'interface
affiche (I24).

CE QUI CHANGE EN VERSION 4.10 — FICHIERS CONSERVÉS À LA MISE À JOUR (2026-12-17)
-------------------------------------------------------------------------------
[outil:<id>] conserver : fichiers d'un outil externe qui contiennent les
réglages de l'utilisateur (PrePoMax : settings.bin, materials.lib) et que
l'onglet « Outils externes » doit garder quand il remplace le dossier de
l'outil (IN2 de hub_installation). Le cœur ne fait que lire et vérifier la
liste (I23) ; c'est hub_installation qui copie.

CE QUI CHANGE EN VERSION 4.9 — SECTION [mise_a_jour] (2026-12-17)
-----------------------------------------------------------------
Dépôt GitHub, canal suivi (stable / developpement) et chemins protégés des
mises à jour de SimulHub. Le cœur ne fait que les lire et vérifier le canal ;
c'est hub_maj qui s'en sert.

CE QUI CHANGE EN VERSION 4.8 — DOSSIERS D'OUTILS LIVRÉS (2026-12-17)
--------------------------------------------------------------------
[general] dossiers_livres : dossiers de {outils} qui font partie de SimulHub
(RadEdit, inp2rad...). Le cœur ne fait que les lire (Configuration.
dossiers_livres) ; hub_installation refuse de les remplacer (IN3).

CE QUI CHANGE EN VERSION 4.7 — RÉGLAGES PERSONNELS SÉPARÉS (2026-12-17)
-----------------------------------------------------------------------
hub_config.ini est à la fois LIVRÉ (il décrit le pipeline et change avec le
code) et PERSONNEL (racines, chemins des outils). Une mise à jour ne pouvait
donc ni le remplacer (réglages perdus) ni le garder (pipeline périmé).

Le .ini livré peut désormais nommer un fichier de surcharge :

    [general]
    fichier_local = hub_config_local.ini

Ce fichier, à côté du .ini, hors dépôt, ne contient que les valeurs changées
par l'utilisateur. Le cœur lit le livré PUIS applique le local (I22). Un .ini
sans `fichier_local` (celui du serveur, ou un ancien .ini) se comporte comme
avant.

CE QUI CHANGE EN VERSION 4.6 — LIBELLÉS ET MESSAGES TRADUISIBLES (2026-12-16)
------------------------------------------------------------------------------
Clé optionnelle `libelle_<langue>` dans les sections du .ini (I21), et
messages du cœur (erreurs de configuration, anomalies du scan) passés par
tr() de coeur/hub_langue. charger_configuration() prend la langue en
argument (par défaut, celle en service).

CE QUI CHANGE EN VERSION 4.5 — OUTIL INTERNE « vue3d » (2026-12-16)
-------------------------------------------------------------------
OUTILS_INTERNES accepte « vue3d » : la vue 3D des .vtkhdf, ouverte dans la
page Vue 3D de SimulHub bureau (I19). Rien d'autre ne change ; le cœur
n'importe toujours ni Qt ni VTK, il ne fait que transporter le nom.

CE QUI CHANGE EN VERSION 4.4 — LE MEME COEUR SOUS LINUX (VERSION SERVEUR)
-------------------------------------------------------------------------
Le cœur est désormais commun à SimulHub de bureau (Windows) et à SimulHub
serveur (Linux, conteneur Docker). Sous Linux, {disque} vaut une chaîne vide et
l'antislash n'est PAS un séparateur de dossiers : c'est un caractère ordinaire
d'un nom de fichier. Une racine écrite pour Windows (« {disque}\\Documents\\
Simulations ») deviendrait donc, sous Linux, un dossier relatif au nom absurde,
introuvable — et une racine introuvable n'est pas une erreur bloquante (I10) :
l'arbre s'afficherait vide, sans autre message qu'une ligne au journal du scan.
C'est le même échec silencieux qu'I17 combat sous Windows.

Sous un système POSIX, une valeur de chemin du .ini (racines, dossier_outils)
contenant un antislash est donc REFUSEE au chargement, avec un message qui
donne l'écriture attendue (I20). Le .ini du serveur écrit « r1 = /etudes ».
Sous Windows, rien ne change.

CE QUI CHANGE EN VERSION 4.1 — PORTABILITE DE LA LETTRE DE DISQUE
------------------------------------------------------------------
SimulHub vit sur un disque amovible. Branché sur une autre machine, ce disque
reçoit une AUTRE lettre (D: devient E:). Tout chemin absolu écrit dans le .ini
devient alors faux, et de la pire façon : une racine absente n'est pas une
erreur bloquante (I10), donc l'arbre des projets s'affiche simplement vide.

Trois variables de chemin sont désormais utilisables dans le .ini :

    {simulhub}  dossier contenant hub_config.ini
    {disque}    lecteur de ce dossier, SANS antislash final (« E: »)
    {outils}    dossier des applications portables (inchangé)

Elles valent dans [general] dossier_outils, dans [racines] et dans les sections
[environnement:...]. Une racine peut aussi s'écrire en relatif : elle est alors
résolue depuis le dossier du .ini.

    [racines]
    r1 = {disque}\\Documents\\Simulations

ATTENTION à l'antislash. Sous Windows, « E:Documents » ne désigne PAS
E:\\Documents mais le dossier courant du lecteur E:. L'antislash doit donc être
écrit dans le .ini, après {disque}. Une valeur qui porte un lecteur sans racine
est refusée au chargement (I17) : sans ce contrôle, le chemin obtenu dépendrait
du dossier courant du processus, ce qui n'est ni reproductible ni diagnostiquable.

CE QUI CHANGE EN VERSION 4.0 — A LIRE AVANT DE TOUCHER AU .INI
---------------------------------------------------------------
Trois clés ont DEMENAGE de [phase:...] vers [outil:...] :

    redirection          -> sortie = flux   + extension_sortie
    sous_dossier_sortie  -> sous_dossier_sortie  (même nom, autre section)
    parallelisable       -> parallelisable       (même nom, autre section)

Motif : une phase peut désormais proposer PLUSIEURS outils interchangeables
(clé `outils`), et l'utilisateur choisit dans les réglages. La conversion des
animations offre le convertisseur VTKHDF de Kitware et l'anim_to_vtk historique
d'OpenRADIOSS. Or ces deux outils n'écrivent pas de la même façon : le premier
prend une série entière et reçoit le nom du fichier à écrire, le second traite
un fichier à la fois et écrit sur la sortie standard. Tant que ces réglages
étaient portés par la phase, changer d'outil en laissait la moitié faux.

Un .ini de version 3 est REFUSE au chargement avec un message qui dit quoi
déplacer. Aucune compatibilité arrière : deux endroits possibles pour la même
information est précisément ce qui rend un fichier de configuration illisible
six mois plus tard.

Deux notions nouvelles accompagnent le changement : le mode d'entrée
« groupe » (une exécution pour toute une série temporelle) et la table
`codes_retour`, qui traduit les codes de sortie des enveloppes en phrases.
================================================================================

ROLE DU MODULE
--------------
Cœur métier de SimulHub. Il répond à une seule question : « qu'est-ce qu'il y a
dans mes dossiers de simulation, et à quelle phase du pipeline correspond chaque
fichier ? »

Il fait trois choses, et rien d'autre :
  1. lire la configuration (hub_config.ini) ;
  2. parcourir les racines pour y trouver les projets et leurs études ;
  3. classer les fichiers par étape, puis les rattacher à des phases.

CE QUI A CHANGE EN VERSION 3
----------------------------
1. La notion de VARIANTE a été SUPPRIMEE. Elle regroupait les fichiers par nom
   de base, mais sur le pipeline réel une seule suite de travail produisait
   trois groupes distincts (« boitier » pour la géométrie, « chute_1m » pour le
   .pmx, « chute_1m_v1 » pour les .rad). La règle retenue est plus simple :
   une étude = un modèle = un .pmx. Un calcul qui diffère devient une AUTRE
   étude. Une étude porte donc une liste plate de fichiers.
   Conséquence assumée : deux calculs qui cohabiteraient par accident dans une
   même étude ne sont plus distingués nulle part.
2. Le PIPELINE est maintenant décrit dans le .ini : des BRANCHES contenant des
   PHASES, et chaque étape déclare les phases où ses fichiers ont un sens.
3. Les branches ne se rejoignent jamais et COEXISTENT : une même étude peut
   avoir des résultats CalculiX (contenus dans le .pmx) et des résultats
   OpenRADIOSS (fichiers sur le disque). On ne choisit pas un parcours.

MODELE POSITIONNEL (inchangé, toujours le point le plus important)
------------------------------------------------------------------
La structure du disque définit le sens. Il n'y a AUCUNE devinette :

    D:\\Documents\\Simulations\\      racine        (niveau 0)
        boitier\\                     PROJET        (niveau 1)
            boitier.step             fichier de projet, partagé
            chute_1m\\                ETUDE         (niveau 2)
                geometrie\\           sous-dossier, absorbé dans l'étude
                calcul\\              idem
            chute_2m\\                ETUDE

Un dossier de niveau 1 est un projet. Un dossier de niveau 2 est une étude.
Tout ce qui se trouve sous une étude lui appartient, quelle que soit la
profondeur.

PLACE DANS L'ARCHITECTURE
-------------------------
    hub_config.ini   configuration (racines, pipeline, classement, outils)
          |
    hub_core.py      CE MODULE : lecture seule du disque, aucune exécution
          |
          +--> hub_actions.py  création de dossiers, import de fichiers (écrit)
          +--> hub_etat.py     avancement déclaré par l'utilisateur (écrit)
          +--> hub_outils.py   lancement des applications externes
          +--> hub_gui.py      interface PySide6

DEUX MODULES ECRIVENT MAINTENANT, avec un partage strict :
  - hub_actions.py n'écrit QUE des choses qui n'existent pas encore (A2 :
    aucun écrasement, sans option) ;
  - hub_etat.py réécrit UNIQUEMENT des fichiers qu'il a lui-même créés, sous
    <etude>/_simulhub/. Il ne touche jamais un fichier de simulation (E1).
Le cœur, lui, n'écrit toujours rien.

VOCABULAIRE
-----------
  Racine    dossier de haut niveau que l'on parcourt (ex. D:\\Simulations).
  Projet    dossier de niveau 1 sous une racine (ex. « boitier »). Il regroupe
            des études et peut porter ses propres fichiers partagés.
  Etude     dossier de niveau 2 (ex. « chute_1m »). Un modèle, un .pmx. C'est
            l'unité de travail et l'unité de transmission.
  Etape     une règle de reconnaissance de fichier (« starter », « animation »).
            Décrite dans le .ini, jamais dans le code.
  Phase     une étape du DEROULE DU TRAVAIL (« Conversion INP2RAD »). Une phase
            peut n'avoir aucun fichier : toute la branche CalculiX est dans ce
            cas, ses résultats restant dans le .pmx.
  Branche   un enchaînement de phases. Le tronc est commun ; les branches
            CalculiX et OpenRADIOSS en partent et ne se rejoignent jamais.
  Depart    étape marquée `depart = oui` : géométrie ou maillage à partir
            duquel une étude commence. Sert UNIQUEMENT à signaler une étude qui
            n'en contient aucun. Ne décide jamais de l'existence d'une étude.

INVARIANTS METIER
-----------------
  I1  Le cœur ne connaît ni Qt, ni aucune interface. Aucun import graphique ici.
  I2  Le cœur ne lance aucun processus externe et n'écrit RIEN sur le disque.
  I3  Un dossier de niveau 1 sous une racine est un projet. Un dossier de
      niveau 2 est une étude. Aucune autre règle ne crée ni ne supprime une
      étude : le contenu des fichiers n'a aucune influence sur son existence.
  I4  Un fichier appartient à l'étude au-dessus de lui, quelle que soit sa
      profondeur. Un fichier posé directement dans un dossier de projet
      appartient au projet et à aucune étude. Un fichier posé directement dans
      une racine n'appartient à rien : il est signalé au journal.
  I5  Le classement d'un fichier est décidé par la PREMIERE règle qui
      correspond, dans l'ordre croissant du champ `ordre`. Une règle large
      (ex. *.rad) placée avant une règle fine (ex. *_0000.rad) masquerait cette
      dernière : l'ordre est donc significatif et doit rester explicite.
  I6  Aucun fichier n'est perdu. Un fichier qui ne correspond à aucune règle est
      rangé dans l'étape spéciale ETAPE_NON_CLASSE et reste visible.
  I7  Le classement ne lit jamais le CONTENU d'un fichier, seulement son nom.
  I8  (REDEFINI EN VERSION 3.3)
      Une étape déclare séparément les phases dont ses fichiers sont l'ENTREE
      et celles dont ils sont la SORTIE. Une phase montre donc ce qu'on lui
      donne et ce qu'elle rend : le starter affiche le _0000.rad qu'il consomme
      et le _0000.out qu'il produit.
      Un fichier peut apparaître dans plusieurs phases, à des titres
      différents. Un fichier qui n'est ni entrée ni sortie de quoi que ce soit
      va dans la pseudo-phase PHASE_AUTRES et reste visible : même logique que
      I6, rien ne disparaît.
      Le champ `masquer_en_sortie` retire un fichier de l'affichage de la phase
      qui le PRODUIT, sans supprimer le lien de production. C'est le cas des
      animations et des courbes : le moteur les produit par centaines, les
      afficher dans sa phase la rendrait illisible, mais le lien reste
      nécessaire pour comparer un jour les dates d'une sortie et de son entrée.
  I9  Aucun chemin, motif, phase ou extension n'est écrit en dur dans ce
      module. Tout vient du .ini.
  I10 Le scan est tolérant. Un dossier illisible (droits, disque débranché) est
      signalé dans le journal et n'interrompt jamais le parcours.
  I11 Les structures de données sont passives : elles sont construites à partir
      du disque, elles ne le lisent jamais elles-mêmes.
  I12 Tous les chemins manipulés sont des pathlib.Path absolus et résolus.
  I14 (VERSION 3.2) Les environnements d'exécution sont décrits dans le .ini et
      résolus au chargement. Le cœur les transporte sans jamais les appliquer :
      construire l'environnement réel d'un processus est du ressort de
      hub_outils (I2). Une variable qui en référence une autre non encore
      déclarée est une erreur de configuration, signalée au démarrage.
  I15 (VERSION 4.0) La façon dont un outil consomme ses entrées et produit ses
      sorties est décrite sur l'OUTIL, jamais sur la phase. Une phase dit
      QUOI faire et avec quels outils possibles ; l'outil dit COMMENT il
      s'appelle. C'est ce qui rend deux outils réellement interchangeables.
      Le cœur valide ces modes au chargement et ne les applique jamais :
      construire une ligne de commande reste le rôle de hub_outils (I2).
  I16 (VERSION 4.0) En mode d'entrée « groupe », les fichiers d'une unité sont
      triés sur leur INDEX NUMERIQUE, et les groupes sont séparés par dossier
      autant que par nom de base. L'ordre définit les pas de temps du fichier
      produit : un tri lexicographique donnerait une animation valide,
      lisible, et fausse. C'est la raison d'être de `constituer_unites`.
  I17 (VERSION 4.1) Aucune lettre de disque n'a besoin d'être écrite dans le
      .ini. Les chemins s'expriment avec {simulhub}, {disque} et {outils}, tous
      dérivés de l'emplacement RÉEL du fichier de configuration au moment du
      chargement, ou en relatif depuis ce fichier. Le texte brut de chaque
      racine est conservé dans Configuration.racines_brutes : c'est lui, et non
      le chemin résolu, que l'interface doit afficher et réécrire, sans quoi le
      premier passage dans les réglages figerait la lettre du jour.
      Une valeur portant un lecteur sans racine (« E:Documents ») est refusée.
  I18 (VERSION 4.2) BRANCHE PRINCIPALE. Une branche peut être marquée
      `principale = oui` dans le .ini : c'est elle que la carte du pipeline
      de l'interface dessine sur la ligne principale, à la suite du tronc ;
      les autres branches se placent au-dessus. Au plus une branche
      principale, jamais le tronc (erreur au chargement). L'utilisateur peut
      en choisir une autre dans ses préférences : `branche_principale(...)`
      applique alors le même repli silencieux que `outil_choisi` (I15), pour
      la même raison — une préférence périmée est un réglage de confort, pas
      une donnée de travail. Sans clé ni préférence : la première branche non
      tronc dans l'ordre d'affichage. Le choix n'a AUCUN effet sur le
      classement des fichiers ni sur l'aval d'une phase.
  I19 (VERSION 4.3) OUTIL INTERNE. Un outil peut déclarer `interne = <nom>`
      dans le .ini : il désigne alors un outil de SimulHub LUI-MÊME, que
      l'interface ouvre dans sa propre fenêtre au lieu de lancer la commande.
      Seuls les noms de OUTILS_INTERNES sont acceptés (erreur au chargement
      sinon) : un nom mal orthographié ne doit pas retomber en silence sur un
      processus séparé. La commande reste déclarée et valide, pour un
      lancement hors de SimulHub. Le cœur transporte le nom ; c'est
      l'interface qui sait ouvrir l'outil.
  I20 (VERSION 4.4) Hors Windows, une valeur de chemin du .ini (racines,
      dossier_outils) ne contient jamais d'antislash : elle est refusée au
      chargement. Un chemin Windows lu sous Linux serait introuvable sans
      erreur (arbre vide, I10). Le contrôle dépend de _ANTISLASH_REFUSE,
      calculé une fois depuis os.name ; les tests le forcent dans les deux
      sens pour valoir sur les deux systèmes.
  I21 (VERSION 4.6) LIBELLÉS TRADUITS. Toute section qui porte un `libelle`
      (branche, phase, étape, outil) peut porter `libelle_<code>` (ex.
      `libelle_en`) : chargé quand la langue en service est <code>, sinon
      `libelle`. De même `codes_retour_<code>` pour un outil (il remplace
      alors toute la table). Une clé absente ou vide n'est pas une erreur : le libellé
      français s'affiche. Seul l'AFFICHAGE change : identifiants, références
      croisées et état des études restent les mêmes quelle que soit la
      langue (LG4 de hub_langue). La langue est lue au CHARGEMENT : une
      configuration chargée ne change pas de langue en cours de route.
  I22 (VERSION 4.7) FICHIER LOCAL DE SURCHARGE. Si [general] fichier_local
      est renseigné dans le .ini livré, ce fichier (un NOM simple, dans le
      dossier du .ini ; un chemin est refusé) est lu APRÈS le livré. Absent,
      il n'est pas une erreur : c'est l'état d'une installation neuve. Règles
      de fusion :
        a) une clé du local remplace la même clé de la même section du livré ;
        b) [racines] est remplacée EN ENTIER si le local la déclare (sinon on
           ne pourrait jamais retirer une racine livrée, comme l'exemple) ;
        c) une section du local absente du livré (renommée ou retirée par une
           mise à jour) est IGNORÉE et signalée dans
           Configuration.avertissements, sans bloquer le démarrage ;
        d) la clé fichier_local elle-même n'est lue que dans le livré.
      Une valeur du local est validée exactement comme une valeur du livré
      (mêmes erreurs au chargement) ; c'est l'interface qui, en cas
      d'erreur, nomme les deux fichiers à vérifier.
      Le cœur ne fait que LIRE ce fichier ; seul hub_reglages l'écrit (R10).
  I23 (VERSION 4.10) FICHIERS CONSERVÉS. [outil:<id>] conserver = a ; b\\c
      liste des fichiers, RELATIFS au dossier de l'outil, que l'installation
      d'une nouvelle version doit garder. Séparateur « ; ». « \\ » et « / »
      acceptés, rangés en « / » (Outil.conserver). Refusés au chargement : un
      chemin absolu, une lettre de lecteur, « .. », une {variable}. Une
      entrée hors du dossier de l'outil permettrait sinon de copier n'importe
      quel fichier du poste.
  I24 (VERSION 4.11) PAGE D'UNE ÉTAPE. [etape:<id>] page = modele | vue3d |
      courbes (PAGES_ETAPE) : la page de bureau qui PROPOSE ces fichiers dans
      sa barre d'étude. Vide (défaut) = proposé nulle part. Une autre valeur
      empêche le démarrage, avec un message : une faute de frappe ne doit
      pas faire disparaître des fichiers en silence. La clé ne décide RIEN
      d'autre (ni l'outil ouvert, ni le classement) ; le nom de la page vient
      du .ini et non du code, règle du projet.
  I25 (VERSION 4.12) FICHIER MODÈLE SIMULHUB. [modele_simulhub] extension
      (défaut .shm : un point suivi de lettres ou chiffres, sinon refus au
      démarrage), dossier_cao (défaut geometrie) et dossier_modele (défaut
      modele). Le fichier modèle d'une CAO <dossier>/<dossier_cao>/x.step
      est <dossier>/<dossier_modele>/x<extension> ; une CAO rangée ailleurs a
      son fichier modèle à côté d'elle. Comparaison des noms de dossiers sans
      la casse (Windows). Le cœur ne crée aucun dossier.
      (4.13) nom_maillage (défaut {base}.inp) : le .inp du mailleur, dans le
      dossier du fichier modèle ; {base} = nom de la CAO sans extension.
      Doit contenir {base} et finir par .inp, sinon refus au démarrage.
  I26 (VERSION 4.14) PROGRAMMES À TÉLÉCHARGER. [telechargement:<dossier>]
      depot = proprio/nom (GitHub) et fichier = nom du fichier joint à la
      release, tous deux obligatoires. Forme vérifiée au chargement : ces deux
      valeurs entrent dans une adresse, ni « / » de trop ni « .. ». Le nom de
      la section est celui du dossier sous {outils}, comparé sans la casse.
  I13 (NOUVEAU) Le cœur ne connaît QUE les faits observés sur le disque. Il
      ignore tout de l'avancement déclaré par l'utilisateur, qui est du ressort
      exclusif de hub_etat.py. C'est ce qui permet à l'interface de montrer les
      deux et de signaler leur désaccord, au lieu de les confondre.

LIMITE CONNUE DU MODELE POSITIONNEL
-----------------------------------
Un projet ne peut pas avoir de sous-dossier « ordinaire » : tout dossier de
niveau 2 est une étude. Pour ranger malgré tout, un dossier dont le nom
commence par le préfixe d'exclusion du .ini (« _ » par défaut) est ignoré.
================================================================================
"""

from __future__ import annotations

import configparser
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from coeur import hub_langue
from coeur.hub_langue import marquer, tr

__version__ = "4.17"

# Canaux de mise à jour acceptés dans [mise_a_jour] canal (VERSION 4.9).
CANAUX_MAJ = ("stable", "developpement")

# Identifiant de l'étape fourre-tout (invariant I6). Le préfixe « _ » évite
# toute collision avec un identifiant défini par l'utilisateur.
ETAPE_NON_CLASSE = "_non_classe"
LIBELLE_NON_CLASSE = marquer("Fichiers non classés")   # traduit à l'affichage

# Pseudo-phase fourre-tout (invariant I8) : reçoit les fichiers dont l'étape ne
# déclare aucune phase (notes, rapports) et ceux qui ne sont pas classés du
# tout. Elle n'est jamais déclarée dans le .ini.
PHASE_AUTRES = "_autres"
LIBELLE_AUTRES = marquer("Autres fichiers")

# Identifiant d'outil réservé : au lieu d'une commande, il demande au système
# d'ouvrir le fichier avec l'application qui lui est associée. Défini ici et non
# dans hub_outils.py pour que la validation de la configuration puisse
# l'accepter sans que le cœur importe le module de lancement (invariant I2).
OUTIL_SYSTEME = "systeme"

# Modes d'entrée d'un outil (invariant I15). Voir la docstring de la classe
# Outil pour ce que chacun signifie.
ENTREE_FICHIER = "fichier"
ENTREE_GROUPE = "groupe"
ENTREES_VALIDES = (ENTREE_FICHIER, ENTREE_GROUPE)

# Modes de sortie d'un outil (invariant I15).
SORTIE_FICHIER = "fichier"
SORTIE_FLUX = "flux"
SORTIE_ARGUMENT = "argument"
SORTIE_VOISIN = "voisin"          # (VERSION 4.16)
SORTIES_VALIDES = (SORTIE_FICHIER, SORTIE_FLUX, SORTIE_ARGUMENT, SORTIE_VOISIN)

# Outils intégrés à SimulHub que l'interface sait ouvrir elle-même (I19).
# « courbes » : l'assistant de courbes, ouvert dans la page Courbes.
# « vue3d »   : (4.5) la vue 3D des .vtkhdf, ouverte dans la page Vue 3D.
OUTILS_INTERNES = ("courbes", "vue3d")

# (VERSION 4.11, I24) Pages de bureau qui proposent des fichiers d'étude.
PAGES_ETAPE = ("modele", "vue3d", "courbes")

# Sorties pour lesquelles SimulHub connaît d'avance le nom du fichier produit, et pour
# lesquelles `extension_sortie` est donc obligatoire.
SORTIES_NOMMEES = (SORTIE_FLUX, SORTIE_ARGUMENT, SORTIE_VOISIN)


# =============================================================================
# Exceptions
# =============================================================================

class ErreurSimulHub(Exception):
    """Exception de base du projet. Tout ce que SimulHub lève en dérive."""


class ErreurConfiguration(ErreurSimulHub):
    """Fichier .ini absent, illisible, ou contenant une règle invalide."""


# =============================================================================
# Structures de données — description du pipeline
# =============================================================================

@dataclass(frozen=True)
class Branche:
    """Un enchaînement de phases, affiché comme un bloc dans la vue processus.

    Attributs :
        identifiant : clé courte, celle qui suit « branche: » dans le .ini.
        libelle     : texte affiché.
        tronc       : vrai pour la branche commune, celle qui précède toutes les
                      autres. Marqué explicitement dans le .ini plutôt que
                      deviné à partir de l'ordre : la devinette est justement ce
                      qu'on cherche à éliminer partout dans ce projet.
        ordre       : ordre d'affichage des blocs.
        principale  : (VERSION 4.2) branche dessinée sur la ligne principale
                      de la carte du pipeline (I18). Jamais vrai pour le tronc.
    """

    identifiant: str
    libelle: str
    tronc: bool
    ordre: int
    principale: bool = False


@dataclass(frozen=True)
class Phase:
    """Une étape du déroulé du travail, à l'intérieur d'une branche.

    Attributs :
        identifiant : clé courte, celle qui suit « phase: » dans le .ini.
        libelle     : texte affiché.
        branche     : identifiant de la branche à laquelle elle appartient.
        ordre       : position DANS SA BRANCHE. Plus petit = plus tôt.
        iteratif    : vrai pour une phase par laquelle on repasse (édition des
                      .rad, puis relance du calcul, puis nouvelle édition).
                      L'interface ne la présente pas comme définitivement
                      acquise. Purement informatif pour le cœur.
        outil       : identifiant de l'outil que cette phase lance sur ses
                      fichiers d'entrée, ou chaîne vide. C'est ce qui permet à
                      l'interface de proposer un bouton « Lancer » sans rien
                      savoir du pipeline (G1).
        outils      : identifiants des outils INTERCHANGEABLES pour cette
                      phase, `outil` compris. Quand il y en a plus d'un,
                      l'interface propose le choix dans les réglages et
                      enregistre la préférence. Une phase qui n'en déclare
                      qu'un se comporte exactement comme avant.
        ouvrir_sortie : ouvrir automatiquement les fichiers produits quand le
                      lancement se termine bien. Utile pour les listings, qu'on
                      relit systématiquement.
        enchainer   : phases à lancer automatiquement à la suite de celle-ci,
                      quand elle se termine bien. Sert à convertir les
                      résultats dès la fin du moteur. Une préférence décide si
                      l'enchaînement est automatique ou proposé.

    CE QUI A QUITTE LA PHASE EN VERSION 4.0
    ---------------------------------------
    `redirection`, `sous_dossier_sortie` et `parallelisable` sont partis dans
    `Outil` (invariant I15). Ils décrivaient le COMPORTEMENT DE L'OUTIL et non
    le déroulé du travail : anim_to_vtk écrit sur la sortie standard, le
    convertisseur VTKHDF écrit un fichier dont on lui donne le nom. Tant que
    ces clés étaient sur la phase, une phase ne pouvait pas offrir le choix
    entre deux outils sans que la moitié de ses réglages devienne fausse.
    """

    identifiant: str
    libelle: str
    branche: str
    ordre: int
    iteratif: bool
    outil: str = ""
    outils: tuple[str, ...] = ()
    ouvrir_sortie: bool = False
    enchainer: tuple[str, ...] = ()


@dataclass(frozen=True)
class Etape:
    """Une règle de reconnaissance de fichier.

    Attributs :
        identifiant : clé courte, celle qui suit « etape: » dans le .ini.
        libelle     : texte affiché à l'utilisateur.
        motif       : expression régulière brute, telle qu'écrite dans le .ini
                      (conservée pour pouvoir l'afficher dans un message
                      d'erreur lisible).
        regex       : la même, compilée. Appliquée en correspondance TOTALE
                      (fullmatch) sur le nom du fichier, extension comprise.
        ordre       : priorité de test. Plus petit = testé en premier (I5).
        depart      : vrai pour les géométries et maillages. Purement
                      informatif : sert à signaler une étude qui n'en contient
                      aucun, jamais à décider si un dossier est une étude (I3).
        entrees     : phases dont ces fichiers sont l'ENTREE, ce qu'on donne
                      à la phase pour qu'elle travaille (I8).
        sorties     : phases dont ces fichiers sont la SORTIE, ce que la phase
                      produit (I8).
        masquer_en_sortie : ne pas afficher ces fichiers dans la phase qui les
                      produit, tout en conservant le lien. Voir I8.
        outil_defaut: identifiant de l'outil ouvert au double-clic. Vide = on
                      laisse l'association de fichiers du système décider.
        page        : (4.11, I24) page de bureau qui propose ces fichiers dans
                      sa barre d'étude ; "" = aucune.
    """

    identifiant: str
    libelle: str
    motif: str
    regex: re.Pattern
    ordre: int
    depart: bool
    entrees: tuple[str, ...]
    sorties: tuple[str, ...]
    masquer_en_sortie: bool
    outil_defaut: str
    page: str = ""

    @property
    def phases(self) -> tuple[str, ...]:
        """Toutes les phases concernées, entrées et sorties confondues.

        Commodité de lecture ; l'affichage doit utiliser `entrees` et `sorties`
        séparément, sans quoi la distinction introduite en 3.3 se perd.
        """
        return tuple(dict.fromkeys(self.entrees + self.sorties))


@dataclass(frozen=True)
class Environnement:
    """Variables d'environnement à poser avant de lancer un outil.

    OpenRADIOSS ne démarre pas sans RAD_CFG_PATH, et ses exécutables ont besoin
    de trouver leurs DLL via le PATH. Décrire cela dans le .ini évite d'avoir à
    modifier les variables système du poste, ce qui demanderait des droits
    qu'on n'a pas, et garde l'installation déplaçable.

    Attributs :
        identifiant : clé courte, celle qui suit « environnement: » dans le .ini.
        variables   : variables à définir, DEJA résolues (chemins absolus).
                      La clé PATH n'y figure jamais : voir `chemins`.
        chemins     : dossiers à ajouter EN TETE du PATH hérité. Le PATH n'est
                      jamais remplacé — le remplacer casserait tout le reste du
                      système pour ce processus.

    Ce module ne fait que transporter ces valeurs. Les appliquer à un processus
    est le travail de hub_outils (invariants I2 et I14).
    """

    identifiant: str
    variables: dict[str, str]
    chemins: tuple[str, ...]


@dataclass(frozen=True)
class Telechargement:
    """Où télécharger un programme externe (I26).

    dossier : dossier sous {outils}, tel qu'écrit dans le .ini.
    depot   : projet GitHub, « propriétaire/nom ».
    fichier : nom exact du fichier joint à la release.
    """
    dossier: str
    depot: str
    fichier: str


@dataclass(frozen=True)
class Outil:
    """Une application externe déclarée dans le .ini.

    `commande` est un gabarit contenant des variables entre accolades
    (« {fichier} », « {outils} »...). La substitution et le lancement sont du
    ressort de hub_outils.py : le cœur se contente de transporter la chaîne.

    `option_ecrasement` résout un problème précis. Certains outils refusent
    d'eux-mêmes d'écraser leurs sorties — c'est le cas de l'enveloppe inp2rad,
    qui protège les .rad édités à la main. L'interface demande DEJA
    confirmation avant de lancer, mais cette réponse ne parvenait pas à
    l'outil : la conversion échouait alors alors que l'utilisateur venait
    d'accepter. L'option déclarée ici est ajoutée à la commande UNIQUEMENT
    quand la confirmation a été donnée. Un outil qui n'en déclare pas se
    comporte comme avant.

    MODES D'ENTREE ET DE SORTIE (VERSION 4.0, invariant I15)
    --------------------------------------------------------
    Deux axes indépendants décrivent la façon dont l'outil travaille. Ils sont
    portés par l'OUTIL et non par la phase, parce qu'ils changent quand on
    change d'outil.

    `entree` :
        « fichier » (défaut) une exécution par fichier d'entrée. Le starter,
                             le moteur, anim_to_vtk legacy.
        « groupe »           une exécution pour toute une série temporelle,
                             groupée par nom de base. Le convertisseur VTKHDF
                             lit les 300 animations d'un calcul et n'écrit
                             qu'un fichier.

    `sortie` :
        « fichier » (défaut) l'outil nomme et écrit son fichier tout seul.
                             SimulHub ne sait pas d'avance ce qui sortira.
        « flux »             l'outil écrit son résultat sur la SORTIE
                             STANDARD ; SimulHub la redirige vers un fichier
                             qu'il nomme. C'est anim_to_vtk.
        « argument »         SimulHub calcule le chemin de sortie et le passe
                             à l'outil dans sa ligne de commande, via les
                             variables {sortie}, {dossier_sortie} et
                             {nom_sortie}.
        « voisin »           (VERSION 4.16) l'outil écrit à côté de son
                             entrée, sous le nom complet de l'entrée suivi de
                             `extension_sortie`, sans qu'on puisse choisir le
                             dossier. SimulHub déplace le fichier dans
                             `sous_dossier_sortie` après un succès. C'est
                             th_to_csv.

    `extension_sortie` est OBLIGATOIRE sauf pour « fichier » : sans
    elle, SimulHub ne saurait pas nommer le fichier qu'il demande. Elle n'a
    aucun sens pour « fichier » et y est refusée, pour éviter de croire qu'on
    a réglé quelque chose.

    `codes_retour` traduit les codes de retour de l'outil en phrases. Les
    enveloppes de ce projet en publient (« 20 : convertisseur non installé ») ;
    sans cette table, l'interface ne pourrait afficher qu'un numéro nu, ce qui
    laisse l'utilisateur sans piste. Le code 0 n'y figure jamais : c'est le
    succès.
    """

    identifiant: str
    libelle: str
    commande: str
    # Identifiant d'une section [environnement:...], ou chaîne vide. Un outil
    # sans environnement déclaré hérite simplement de celui de SimulHub.
    environnement: str = ""
    # Argument à ajouter quand l'utilisateur a confirmé un écrasement.
    option_ecrasement: str = ""
    # Voir le bloc « MODES D'ENTREE ET DE SORTIE » ci-dessus.
    entree: str = ENTREE_FICHIER
    sortie: str = SORTIE_FICHIER
    extension_sortie: str = ""
    # Sous-dossier de l'étude où ranger ce que l'outil produit, ou chaîne vide
    # pour laisser le résultat à côté de son entrée. Evite de noyer 240 .vtk au
    # milieu des animations brutes.
    sous_dossier_sortie: str = ""
    # Autorise plusieurs exécutions simultanées. A ne déclarer que si elles
    # sont réellement indépendantes : un outil qui écrit des fichiers
    # temporaires dans son dossier de travail les verrait entrer en collision.
    # Le NOMBRE d'exécutions simultanées est une préférence, pas une valeur du
    # .ini : il dépend de la machine, pas du pipeline.
    parallelisable: bool = False
    # code de retour -> phrase explicative. Voir ci-dessus.
    codes_retour: dict[int, str] = field(default_factory=dict)
    # (VERSION 4.3, I19) Nom d'un outil intégré à SimulHub (« courbes »), que
    # l'interface ouvre elle-même au lieu de lancer `commande`. Vide pour un
    # outil externe ordinaire.
    interne: str = ""
    # (VERSION 4.10, I23) Fichiers à garder lors d'une nouvelle installation
    # de l'outil, relatifs à son dossier, en « / ». Vide : rien de gardé.
    conserver: list[str] = field(default_factory=list)

    def message_du_code(self, code: int) -> str:
        """Phrase expliquant un code de retour, ou chaîne vide si inconnu.

        Rendre une chaîne vide plutôt que d'inventer un texte : l'interface
        affiche alors le code nu, ce qui reste plus honnête qu'un message
        générique laissant croire à un diagnostic.
        """
        return self.codes_retour.get(int(code), "")


def sortie_voisine(outil: Outil, entree: Path) -> Path | None:
    """Fichier qu'un outil en mode « voisin » écrira pour cette entrée, ou None.

    Le nom COMPLET de l'entrée est gardé, sans retirer d'extension : pour
    « essai_v1.2T01 », ce qui suit le point fait partie du nom du calcul.
    """
    if outil.sortie != SORTIE_VOISIN:
        return None
    return entree.with_name(entree.name + outil.extension_sortie)


# =============================================================================
# Structures de données — contenu du disque
# =============================================================================

@dataclass(frozen=True)
class Fichier:
    """Un fichier trouvé sur le disque, une fois classé."""

    chemin: Path
    etape: str            # identifiant d'Etape, ou ETAPE_NON_CLASSE
    base: str             # nom sans suffixe, alimente la variable {base}
    index: str | None     # numéro extrait du nom (ex. « 003 » pour runA003)
    taille: int           # en octets
    horodatage: float     # date de dernière modification (time.time())
    sous_chemin: str = ""  # dossier parent, relatif à l'étude ; "" à sa racine

    @property
    def nom(self) -> str:
        return self.chemin.name

    @property
    def nom_affiche(self) -> str:
        """Nom précédé de son sous-dossier, pour lever l'ambiguïté.

        Depuis que l'étude absorbe ses sous-dossiers (I4), deux fichiers de même
        nom peuvent cohabiter dans une même étude. L'interface doit afficher
        ceci et non `nom`, sans quoi ils sont indiscernables.
        """
        return f"{self.sous_chemin}/{self.nom}" if self.sous_chemin else self.nom


@dataclass
class ContenuPhase:
    """Les fichiers d'une phase, séparés selon leur rôle (I8).

    `entrees` : ce que la phase consomme, ce qu'on lui donne pour travailler.
    `sorties` : ce qu'elle produit.

    Un même fichier se retrouve en sortie d'une phase et en entrée de la
    suivante — c'est le cas normal, pas une anomalie.
    """

    entrees: list[Fichier] = field(default_factory=list)
    sorties: list[Fichier] = field(default_factory=list)

    def tous(self) -> list[Fichier]:
        """Entrées puis sorties, sans doublon, dans cet ordre."""
        vus: dict[Path, Fichier] = {}
        for fichier in self.entrees + self.sorties:
            vus.setdefault(fichier.chemin, fichier)
        return list(vus.values())

    @property
    def vide(self) -> bool:
        return not self.entrees and not self.sorties


@dataclass(frozen=True)
class Unite:
    """Une exécution d'outil et les fichiers d'entrée qu'elle traite (I15).

    En mode « fichier », une unité porte un seul fichier et il y a autant
    d'unités que d'entrées. En mode « groupe », une unité porte toute une série
    temporelle et il y a une unité par nom de base.

    Cette structure existe pour que le reste du programme n'ait plus à savoir
    lequel des deux modes s'applique : l'interface parcourt des unités, sans
    condition.

    Attributs :
        fichiers : entrées de cette exécution, DEJA TRIEES (voir I16).
        base     : nom de base commun. Sert à nommer le fichier produit quand
                   c'est SimulHub qui le nomme.
    """

    fichiers: tuple[Fichier, ...]
    base: str

    @property
    def principal(self) -> Fichier:
        """Premier fichier de l'unité.

        Il sert de référence pour tout ce qui ne dépend pas du groupe entier :
        le dossier de travail, la variable {fichier}, l'affichage. En mode
        « fichier » c'est le seul fichier ; en mode « groupe » c'est le premier
        pas de temps, dont le dossier est aussi celui de tous les autres.
        """
        return self.fichiers[0]

    @property
    def dossier(self) -> Path:
        """Dossier du premier fichier.

        En mode « groupe », c'est le dossier passé aux outils qui prennent un
        RÉPERTOIRE d'entrée plutôt qu'une liste de fichiers. Rien ne garantit
        formellement que tous les fichiers d'une série soient dans le même
        dossier ; en pratique OpenRADIOSS les écrit tous là où il tourne, et
        `constituer_unites` sépare de toute façon les groupes par dossier
        (I16).
        """
        return self.principal.chemin.parent

    @property
    def libelle(self) -> str:
        """Texte à afficher pour cette exécution."""
        if len(self.fichiers) == 1:
            return self.principal.nom_affiche
        return tr("{base} ({n} fichiers)").format(base=self.base, n=len(self.fichiers))


def constituer_unites(entrees: Iterable[Fichier],
                      mode: str = ENTREE_FICHIER) -> list[Unite]:
    """Découpe les entrées d'une phase en exécutions (I15, I16).

    Args:
        entrees : fichiers d'entrée de la phase, dans l'ordre du scan.
        mode    : ENTREE_FICHIER (une exécution par fichier) ou ENTREE_GROUPE
                  (une exécution par série temporelle).

    Returns:
        La liste des unités. Vide si `entrees` l'est.

    Raises:
        ValueError : mode inconnu. Le .ini est validé au chargement, donc
                     ceci ne peut venir que d'un appel fautif dans le code.

    POURQUOI LE TRI EST CRITIQUE
    ----------------------------
    En mode groupe, l'ordre des fichiers passés à l'outil définit l'ordre des
    PAS DE TEMPS de l'animation produite. Un tri lexicographique donnerait
    « A001, A0010, A002 » et produirait un fichier valide, lisible, et faux —
    exactement le mode de défaillance silencieuse que ce projet élimine
    partout. On trie donc sur `index` converti en ENTIER.

    POURQUOI ON SEPARE AUSSI PAR DOSSIER
    ------------------------------------
    Deux calculs rangés dans deux sous-dossiers d'une même étude peuvent porter
    le même nom de base. Les fondre en une seule série mélangerait deux
    calculs. La clé de groupe est donc (dossier, base), pas la base seule.
    """
    if mode not in ENTREES_VALIDES:
        raise ValueError(tr("Mode d'entrée inconnu : « {mode} ».").format(mode=mode))

    fichiers = list(entrees)
    if mode == ENTREE_FICHIER:
        return [Unite(fichiers=(f,), base=f.base) for f in fichiers]

    # dict et non defaultdict : l'ordre d'insertion fixe l'ordre des groupes,
    # donc celui des exécutions, ce qui rend l'affichage reproductible.
    groupes: dict[tuple[str, str], list[Fichier]] = {}
    for fichier in fichiers:
        groupes.setdefault((str(fichier.chemin.parent), fichier.base), []).append(fichier)

    unites: list[Unite] = []
    for (_dossier, base), lot in groupes.items():
        unites.append(Unite(fichiers=tuple(sorted(lot, key=_rang_dans_la_serie)), base=base))
    return unites


def _rang_dans_la_serie(fichier: Fichier) -> tuple[int, str]:
    """Clé de tri d'un fichier dans une série temporelle.

    `index` est une chaîne extraite par le motif de l'étape : « 001 », « 1000 ».
    On la convertit en entier, sans quoi A1000 passerait avant A002.

    Un fichier sans index, ou dont l'index n'est pas un nombre, est placé EN
    TETE (-1) et non ignoré : invariant I6, rien ne disparaît. Le second
    critère départage deux fichiers de même index, ce qui ne devrait pas
    arriver mais rend le tri déterministe.
    """
    try:
        rang = int(fichier.index) if fichier.index else -1
    except ValueError:
        rang = -1
    return (rang, fichier.nom)


@dataclass
class _PorteurDeFichiers:
    """Base commune à Etude et Projet : un dossier et ses fichiers.

    Factorisée parce qu'un projet porte ses propres fichiers partagés (une
    géométrie, un cahier des charges) exactement comme une étude porte les
    siens. Structure passive : elle ne lit pas le disque (I11).

    Depuis la version 3, `fichiers` est une LISTE PLATE. Les variantes ont
    disparu : le regroupement se fait maintenant par phase, à la demande, via
    fichiers_par_phase().
    """

    chemin: Path
    fichiers: list[Fichier] = field(default_factory=list)

    @property
    def nom(self) -> str:
        return self.chemin.name

    def ajouter(self, fichier: Fichier) -> None:
        self.fichiers.append(fichier)

    def tous_fichiers(self) -> list[Fichier]:
        """Tous les fichiers du porteur.

        Conservée malgré la liste plate : c'est le nom utilisé partout ailleurs,
        et il reste explicite face à l'attribut `fichiers`.
        """
        return list(self.fichiers)

    @property
    def nombre_fichiers(self) -> int:
        return len(self.fichiers)

    @property
    def horodatage(self) -> float:
        return max((f.horodatage for f in self.fichiers), default=0.0)

    @property
    def taille(self) -> int:
        """Poids total des fichiers, en octets.

        Les tailles sont relevées pendant le scan, au même appel système que
        les dates : le calcul ne coûte donc aucun accès disque supplémentaire.
        """
        return sum(f.taille for f in self.fichiers)

    def fichiers_par_etape(self) -> dict[str, list[Fichier]]:
        """Regroupe les fichiers par identifiant d'étape, sans rien perdre."""
        groupes: dict[str, list[Fichier]] = {}
        for fichier in self.fichiers:
            groupes.setdefault(fichier.etape, []).append(fichier)
        return groupes

    def contenu_par_phase(self, config: Configuration) -> dict[str, ContenuPhase]:
        """Range les fichiers par phase, en séparant entrées et sorties (I8).

        Une phase montre ce qu'on lui donne et ce qu'elle rend. Le starter
        affiche ainsi le _0000.rad qu'il consomme ET le _0000.out qu'il produit,
        ce qu'une simple liste par phase ne permettait pas.

        Un fichier peut figurer dans plusieurs phases à des titres différents :
        un _0000.rad est la sortie de la conversion et l'entrée du starter.

        Les fichiers marqués `masquer_en_sortie` sont retirés de la phase qui
        les produit, mais restent dans les phases qui les consomment. C'est ce
        qui garde la phase du moteur lisible malgré des centaines d'animations.

        Un fichier qui n'est ni entrée ni sortie de quoi que ce soit, y compris
        un fichier non classé, va dans PHASE_AUTRES : rien ne disparaît.

        Returns:
            identifiant_de_phase -> ContenuPhase, listes triées par nom affiché
            pour que l'ordre à l'écran soit stable d'un scan à l'autre.
        """
        groupes: dict[str, ContenuPhase] = {}

        def bloc(identifiant: str) -> ContenuPhase:
            return groupes.setdefault(identifiant, ContenuPhase())

        for fichier in self.fichiers:
            etape = config.etape(fichier.etape)
            if etape is None or not etape.phases:
                bloc(PHASE_AUTRES).entrees.append(fichier)
                continue
            for identifiant_phase in etape.entrees:
                bloc(identifiant_phase).entrees.append(fichier)
            if not etape.masquer_en_sortie:
                for identifiant_phase in etape.sorties:
                    bloc(identifiant_phase).sorties.append(fichier)

        for contenu in groupes.values():
            contenu.entrees.sort(key=lambda f: f.nom_affiche.lower())
            contenu.sorties.sort(key=lambda f: f.nom_affiche.lower())
        return groupes

    def fichiers_pour_page(self, config: Configuration, page: str) -> list[Fichier]:
        """Fichiers proposés par une page de bureau (I24), triés par chemin
        relatif. Une page inconnue ne propose rien (aucune erreur : c'est le
        chargement du .ini qui refuse une page inconnue)."""
        etapes = {e.identifiant for e in config.etapes if page and e.page == page}
        trouves = [f for f in self.fichiers if f.etape in etapes]
        return sorted(trouves, key=lambda f: (f.sous_chemin.lower(), f.nom.lower()))

    def fichiers_de_phase(self, config: Configuration,
                          identifiant_phase: str) -> list[Fichier]:
        """Tous les fichiers d'une phase, entrées et sorties confondues.

        Utile quand la distinction n'a pas d'intérêt, par exemple pour compter.
        """
        contenu = self.contenu_par_phase(config).get(identifiant_phase)
        return contenu.tous() if contenu else []


@dataclass
class Etude(_PorteurDeFichiers):
    """Une analyse d'une configuration : un dossier de niveau 2 (I3).

    Elle existe du seul fait de sa position. Une étude vide est une étude : elle
    apparaît dans la liste, avec zéro fichier. C'est voulu — on vient de la
    créer et on n'a pas encore importé la géométrie.

    Depuis la version 3, une étude correspond à UN modèle, donc à un seul .pmx.
    Un calcul qui diffère donne lieu à une autre étude.
    """

    nom_projet: str = ""

    def a_fichier_depart(self, config: Configuration) -> bool:
        """Vrai si l'étude contient au moins une géométrie ou un maillage.

        Sert à signaler une étude incomplète dans l'interface. Ne conditionne
        jamais son existence (I3).
        """
        departs = {e.identifiant for e in config.etapes if e.depart}
        return any(f.etape in departs for f in self.fichiers)


@dataclass
class Projet(_PorteurDeFichiers):
    """Un dossier de niveau 1 : un regroupement d'études (I3).

    `fichiers` contient ses fichiers propres, c'est-à-dire ceux posés
    directement dans son dossier — typiquement une géométrie partagée par
    plusieurs études.
    """

    etudes: list[Etude] = field(default_factory=list)

    @property
    def horodatage(self) -> float:
        """Le plus récent entre ses fichiers propres et ceux de ses études."""
        dates = [f.horodatage for f in self.fichiers]
        dates += [e.horodatage for e in self.etudes]
        return max(dates, default=0.0)

    @property
    def taille(self) -> int:
        """Poids du projet : ses fichiers propres et ceux de toutes ses études."""
        return sum(f.taille for f in self.fichiers) + sum(e.taille for e in self.etudes)


# =============================================================================
# Configuration
# =============================================================================

@dataclass
class Configuration:
    """Contenu utile de hub_config.ini, une fois validé."""

    chemin_ini: Path
    racines: list[Path]
    etapes: list[Etape]             # déjà triées par `ordre` croissant (I5)
    branches: list[Branche]         # déjà triées par `ordre` croissant
    phases: list[Phase]             # déjà triées (branche, puis ordre)
    outils: dict[str, Outil]
    environnements: dict[str, Environnement]
    profondeur_etude: int           # niveaux explorés SOUS une étude
    dossiers_ignores: set[str]      # noms exacts, comparés en minuscules
    prefixe_ignore: str             # tout dossier commençant ainsi est ignoré
    sous_dossiers_etude: list[str]  # squelette créé par hub_actions
    dossier_outils: Path            # racine des applications portables
    dossier_etat: str               # sous-dossier d'état dans chaque étude
    fichier_etat: str               # nom du fichier d'état
    seuil_repli: int                # au-delà, l'interface replie une série

    # Texte des racines TEL QU'ECRIT dans le .ini, variables non substituées
    # (I17), dans le même ordre que `racines`. Sert à l'interface : c'est ce
    # texte qu'elle affiche et réécrit. Valeur par défaut vide pour qu'une
    # Configuration construite à la main dans un test reste valide.
    racines_brutes: list[str] = field(default_factory=list)

    # (VERSION 4.7, I22) Fichier local de surcharge déclaré par le livré, qu'il
    # existe ou non ; None si le livré n'en déclare pas. Et les remarques non
    # bloquantes de la fusion (sections du local inconnues du livré), que
    # l'interface ajoute à son journal.
    chemin_local: Path | None = None
    avertissements: list[str] = field(default_factory=list)
    # (VERSION 4.8) Dossiers de {outils} livrés avec SimulHub, que
    # l'installation d'outils ne doit jamais remplacer (IN3 de
    # hub_installation). Noms tels qu'écrits dans le .ini.
    dossiers_livres: list[str] = field(default_factory=list)
    # (VERSION 4.9) Section [mise_a_jour] : dépôt « proprio/nom » (vide =
    # mises à jour indisponibles), canal (CANAUX_MAJ) et motifs protégés.
    maj_depot: str = ""
    maj_canal: str = "stable"
    maj_proteges: list[str] = field(default_factory=list)
    # (VERSION 4.17) Fichiers non ajoutés s'ils sont absents (MJ7 de hub_maj).
    maj_facultatifs: list[str] = field(default_factory=list)
    # (VERSION 4.14, I26) Programmes à télécharger, par dossier en minuscules.
    telechargements: dict[str, Telechargement] = field(default_factory=dict)
    # (VERSION 4.12, I25) Section [modele_simulhub].
    modele_extension: str = ".shm"
    modele_dossier_cao: str = "geometrie"
    modele_dossier: str = "modele"
    modele_nom_maillage: str = "{base}.inp"

    # --- accès aux étapes ----------------------------------------------------

    def etape(self, identifiant: str) -> Etape | None:
        """Retrouve une étape par son identifiant (None si inconnue)."""
        for e in self.etapes:
            if e.identifiant == identifiant:
                return e
        return None

    def libelle_etape(self, identifiant: str) -> str:
        """Libellé affichable d'une étape, y compris l'étape fourre-tout."""
        if identifiant == ETAPE_NON_CLASSE:
            return tr(LIBELLE_NON_CLASSE)  # LG8-ok
        etape = self.etape(identifiant)
        return etape.libelle if etape else identifiant

    def environnement(self, identifiant: str) -> Environnement | None:
        """Retrouve un environnement par son identifiant (None si absent)."""
        return self.environnements.get(identifiant)

    def environnement_de(self, outil: Outil | None) -> Environnement | None:
        """Environnement déclaré par un outil, ou None s'il n'en a pas.

        Commodité pour hub_outils, qui reçoit un Outil et non un identifiant.
        """
        if outil is None or not outil.environnement:
            return None
        return self.environnements.get(outil.environnement)

    def outils_de_phase(self, phase: "Phase") -> list[Outil]:
        """Outils interchangeables d'une phase, le défaut en tête (I15).

        Liste vide pour une phase qui ne lance rien. L'interface s'en sert pour
        décider s'il y a un choix à proposer dans les réglages.
        """
        return [self.outils[i] for i in phase.outils if i in self.outils]

    def outil_choisi(self, phase: "Phase", preference: str = "") -> Outil | None:
        """Outil à lancer pour une phase, en tenant compte de la préférence.

        Args:
            phase      : la phase concernée.
            preference : identifiant retenu par l'utilisateur, ou chaîne vide.

        Returns:
            L'outil préféré s'il est encore déclaré ET encore proposé par la
            phase, sinon celui du .ini, sinon None.

        Le repli est SILENCIEUX, et c'est le seul endroit du projet où on
        s'autorise cela. Une préférence pointant un outil retiré du .ini est un
        réglage de confort périmé, pas une donnée de travail : refuser de
        démarrer pour cette raison serait disproportionné. Le .ini, lui, reste
        la référence et échoue bruyamment s'il est incohérent.
        """
        if preference and preference in phase.outils and preference in self.outils:
            return self.outils[preference]
        return self.outils.get(phase.outil) if phase.outil else None

    # --- accès au pipeline ---------------------------------------------------

    def phase(self, identifiant: str) -> Phase | None:
        """Retrouve une phase par son identifiant (None si inconnue)."""
        for p in self.phases:
            if p.identifiant == identifiant:
                return p
        return None

    def libelle_phase(self, identifiant: str) -> str:
        """Libellé affichable d'une phase, y compris la pseudo-phase fourre-tout."""
        if identifiant == PHASE_AUTRES:
            return tr(LIBELLE_AUTRES)  # LG8-ok
        phase = self.phase(identifiant)
        return phase.libelle if phase else identifiant

    def branche(self, identifiant: str) -> Branche | None:
        """Retrouve une branche par son identifiant (None si inconnue)."""
        for b in self.branches:
            if b.identifiant == identifiant:
                return b
        return None

    def phases_de_branche(self, identifiant_branche: str) -> list[Phase]:
        """Phases d'une branche, dans l'ordre de déroulement."""
        return [p for p in self.phases if p.branche == identifiant_branche]

    def branche_tronc(self) -> Branche | None:
        """La branche commune, marquée `tronc = oui` dans le .ini."""
        for b in self.branches:
            if b.tronc:
                return b
        return None

    def branche_principale(self, preference: str = "") -> Branche | None:
        """Branche de la ligne principale de la carte du pipeline (I18).

        Args:
            preference : identifiant choisi par l'utilisateur, ou chaîne vide.

        Returns:
            La branche préférée si elle existe et n'est pas le tronc ; sinon
            celle marquée `principale = oui` ; sinon la première branche non
            tronc ; None s'il n'y a aucune branche hors du tronc.
        """
        hors_tronc = [b for b in self.branches if not b.tronc]
        for branche in hors_tronc:
            if preference and branche.identifiant == preference:
                return branche
        for branche in hors_tronc:
            if branche.principale:
                return branche
        return hors_tronc[0] if hors_tronc else None

    def phases_en_amont(self, identifiant_phase: str) -> list[str]:
        """Phases dont celle-ci dépend : l'inverse exact de phases_en_aval.

        Pour une phase de branche : le début de sa branche et TOUT le tronc.
        Pour une phase du tronc : le début du tronc seulement. Sert à
        hub_etat.prochaine_phase (une phase n'est suggérée que si son amont
        est fait).

        Returns:
            Les identifiants, dans l'ordre du pipeline. Vide pour une phase
            inconnue ou pour la première phase du tronc.
        """
        if self.phase(identifiant_phase) is None:
            return []
        return [
            autre.identifiant
            for autre in self.phases
            if identifiant_phase in self.phases_en_aval(autre.identifiant)
        ]

    def phases_en_aval(self, identifiant_phase: str) -> list[str]:
        """Phases situées après celle-ci, au sens du pipeline.

        Sert à proposer de marquer l'aval « à refaire » quand on revient sur une
        phase — typiquement après une édition des .rad.

        Deux cas, parce que le pipeline branche :
          - phase du TRONC : en aval, il y a la suite du tronc ET toutes les
            phases de toutes les autres branches, puisqu'elles en dépendent
            toutes ;
          - phase d'une branche : en aval, il n'y a que la suite de CETTE
            branche. Les branches ne se rejoignent jamais, un calcul CalculiX
            n'invalide pas un calcul OpenRADIOSS.

        Returns:
            Les identifiants des phases en aval, dans l'ordre du pipeline.
            Liste vide si la phase est inconnue ou terminale.
        """
        phase = self.phase(identifiant_phase)
        if phase is None:
            return []
        branche = self.branche(phase.branche)
        est_tronc = bool(branche and branche.tronc)

        aval: list[str] = []
        for autre in self.phases:
            if autre.identifiant == phase.identifiant:
                continue
            if autre.branche == phase.branche:
                if autre.ordre > phase.ordre:
                    aval.append(autre.identifiant)
            elif est_tronc:
                # Toutes les branches partent du tronc : elles sont en aval.
                aval.append(autre.identifiant)
        return aval


# =============================================================================
# Lecture de la configuration
# =============================================================================

def _en_booleen(valeur: str | None, defaut: bool = False) -> bool:
    """Interprète oui/non, true/false, 1/0. Tolérant à la casse et aux espaces."""
    if valeur is None:
        return defaut
    return valeur.strip().lower() in {"oui", "true", "vrai", "1", "yes", "o"}


def _en_liste(valeur: str | None) -> list[str]:
    """Découpe une valeur « a, b, c » du .ini en liste, en ignorant les vides."""
    if not valeur:
        return []
    return [element.strip() for element in valeur.split(",") if element.strip()]


def _libelle(bloc: configparser.SectionProxy, identifiant: str, langue: str) -> str:
    """Libellé affiché d'une section du .ini dans la langue demandée (I21).

    `libelle_<langue>` s'il est écrit et non vide, sinon `libelle`, sinon
    l'identifiant. Le français est la langue source : pour « fr », seule la
    clé `libelle` compte.
    """
    if langue and langue != hub_langue.LANGUE_SOURCE:
        traduit = bloc.get(f"libelle_{langue}", "").strip()
        if traduit:
            return traduit
    return bloc.get("libelle", identifiant).strip()


def _lire_branches(lecteur: configparser.ConfigParser, langue: str) -> list[Branche]:
    """Construit les branches déclarées, triées par ordre d'affichage.

    Aucune branche n'est une configuration valide : le pipeline est alors
    simplement vide et tous les fichiers atterrissent dans PHASE_AUTRES. C'est
    ce qui permet aux tests de hub_actions d'utiliser un .ini minimal.
    """
    branches: list[Branche] = []
    identifiants: set[str] = set()
    for section in lecteur.sections():
        if not section.startswith("branche:"):
            continue
        identifiant = section.split(":", 1)[1].strip()
        if identifiant in identifiants:
            raise ErreurConfiguration(tr("Branche déclarée deux fois : « {identifiant} ».").format(identifiant=identifiant))
        identifiants.add(identifiant)
        bloc = lecteur[section]
        branches.append(
            Branche(
                identifiant=identifiant,
                libelle=_libelle(bloc, identifiant, langue),
                tronc=_en_booleen(bloc.get("tronc", "non")),
                ordre=int(bloc.get("ordre", "100")),
                principale=_en_booleen(bloc.get("principale", "non")),
            )
        )

    # Une seule branche peut être le tronc : deux troncs rendraient
    # phases_en_aval() ambigu, et le message d'erreur doit venir maintenant.
    troncs = [b.identifiant for b in branches if b.tronc]
    if len(troncs) > 1:
        raise ErreurConfiguration(
            tr("Plusieurs branches marquées « tronc = oui » : {liste}. "
               "Une seule branche peut être le tronc commun.").format(liste=', '.join(sorted(troncs)))
        )

    # I18 : une seule branche principale, et jamais le tronc. Deux branches
    # principales rendraient la carte ambiguë ; le tronc est déjà dessiné en
    # tête de la ligne principale.
    principales = [b.identifiant for b in branches if b.principale]
    if len(principales) > 1:
        raise ErreurConfiguration(
            tr("Plusieurs branches marquées « principale = oui » : "
               "{liste}. Une seule est possible.").format(liste=', '.join(sorted(principales)))
        )
    for branche in branches:
        if branche.principale and branche.tronc:
            raise ErreurConfiguration(
                tr("La branche « {identifiant} » est à la fois le tronc et la "
                   "branche principale : retirez « principale = oui », le tronc est "
                   "toujours dessiné en tête de la ligne principale.").format(identifiant=branche.identifiant)
            )

    branches.sort(key=lambda b: (b.ordre, b.identifiant))
    return branches


def _lire_phases(lecteur: configparser.ConfigParser,
                 branches: list[Branche], langue: str) -> list[Phase]:
    """Construit les phases déclarées, triées par branche puis par ordre.

    Une phase qui référence une branche inexistante est refusée AU CHARGEMENT :
    sinon elle disparaîtrait simplement de l'affichage, sans message, ce qui est
    exactement le mode de défaillance que ce projet cherche à éliminer.
    """
    connues = {b.identifiant: b for b in branches}
    phases: list[Phase] = []
    identifiants: set[str] = set()

    for section in lecteur.sections():
        if not section.startswith("phase:"):
            continue
        identifiant = section.split(":", 1)[1].strip()
        if identifiant in identifiants:
            raise ErreurConfiguration(tr("Phase déclarée deux fois : « {identifiant} ».").format(identifiant=identifiant))
        if identifiant.startswith("_"):
            raise ErreurConfiguration(
                tr("[{section}] : le préfixe « _ » est réservé aux pseudo-phases "
                   "internes de SimulHub.").format(section=section)
            )
        identifiants.add(identifiant)
        bloc = lecteur[section]
        identifiant_branche = bloc.get("branche", "").strip()
        if identifiant_branche not in connues:
            raise ErreurConfiguration(
                tr("[{section}] référence la branche « {identifiant_branche} », "
                   "qui n'est déclarée nulle part.").format(section=section, identifiant_branche=identifiant_branche)
            )
        # I15 : ces trois clés ont déménagé dans [outil:...] en version 4.0.
        # On REFUSE au chargement au lieu de les ignorer. Ignorées, une phase
        # perdrait sa redirection sans un mot et anim_to_vtk écrirait son VTK
        # dans le vide : panne silencieuse, exactement ce qu'on élimine.
        for ancienne in ("redirection", "sous_dossier_sortie", "parallelisable"):
            if bloc.get(ancienne) is not None:
                raise ErreurConfiguration(
                    tr("[{section}] : la clé « {ancienne} » a été déplacée dans la "
                       "section [outil:...] en version 4.0, car elle décrit le "
                       "comportement de l'outil et non le déroulé du travail.\n"
                       "Déplacez-la vers [outil:{outil}]. "
                       "« redirection » s'y appelle maintenant « sortie = flux » "
                       "plus « extension_sortie ».").format(section=section, ancienne=ancienne, outil=bloc.get('outil', '?').strip())
                )

        outil_defaut = bloc.get("outil", "").strip()
        # `outils` liste les outils interchangeables. Absente, la phase n'en a
        # qu'un : on construit la liste pour que le reste du code n'ait qu'un
        # seul cas à traiter.
        outils_possibles = _en_liste(bloc.get("outils"))
        if outil_defaut and outil_defaut not in outils_possibles:
            # Le défaut est mis EN TETE : la préférence est facultative, et
            # l'ordre de la liste est celui présenté dans les réglages.
            outils_possibles.insert(0, outil_defaut)
        if outils_possibles and not outil_defaut:
            raise ErreurConfiguration(
                tr("[{section}] : « outils » est déclaré sans « outil ». "
                   "La clé « outil » désigne le choix par défaut et reste "
                   "obligatoire : sans elle, une préférence absente ou périmée "
                   "ne saurait sur quoi retomber.").format(section=section)
            )

        phases.append(
            Phase(
                identifiant=identifiant,
                libelle=_libelle(bloc, identifiant, langue),
                branche=identifiant_branche,
                ordre=int(bloc.get("ordre", "100")),
                iteratif=_en_booleen(bloc.get("iteratif", "non")),
                outil=outil_defaut,
                outils=tuple(outils_possibles),
                ouvrir_sortie=_en_booleen(bloc.get("ouvrir_sortie", "non")),
                enchainer=tuple(_en_liste(bloc.get("enchainer"))),
            )
        )

    # Tri global : d'abord l'ordre de la branche, puis l'ordre dans la branche.
    # Partout ailleurs on suppose cette liste déjà ordonnée.
    rang_branche = {b.identifiant: b.ordre for b in branches}
    phases.sort(key=lambda p: (rang_branche.get(p.branche, 999), p.ordre, p.identifiant))
    return phases


def _lire_fichiers_conserves(brut: str | None, origine: str) -> list[str]:
    """Lit « conserver = a ; b\\c » d'une section d'outil (I23).

    Returns:
        chemins relatifs en « / », dans l'ordre, sans doublon.

    Raises:
        ErreurConfiguration : chemin absolu, lecteur, « .. » ou {variable}.
    """
    resultat: list[str] = []
    for morceau in (brut or "").split(";"):
        valeur = morceau.strip().replace("\\", "/")
        if not valeur:
            continue
        parties = [p for p in valeur.split("/") if p not in ("", ".")]
        if (valeur.startswith("/") or re.match(r"^[A-Za-z]:", valeur)
                or ".." in parties or "{" in valeur or not parties):
            raise ErreurConfiguration(
                tr("[{origine}] conserver : « {valeur} » doit être un chemin relatif "
                   "au dossier de l'outil, sans « .. », sans lecteur ni variable.")
                .format(origine=origine, valeur=morceau.strip()))
        relatif = "/".join(parties)
        if relatif not in resultat:
            resultat.append(relatif)
    return resultat


def _lire_codes_retour(brut: str | None, origine: str) -> dict[int, str]:
    """Lit une table « code = explication », une entrée par ligne.

    Format attendu dans le .ini (valeur multi-lignes, lignes indentées) :

        codes_retour =
            2 = Le dossier des animations n'existe pas
            20 = Le convertisseur n'est pas installé

    Args:
        brut    : valeur lue, ou None si la clé est absente.
        origine : nom de section, pour les messages d'erreur.

    Returns:
        Un dictionnaire vide si la clé est absente : un outil sans table
        déclarée reste parfaitement utilisable, l'interface affiche alors le
        code nu.

    Raises:
        ErreurConfiguration : ligne mal formée, ou code 0 déclaré. Le code 0
            est le succès ; lui donner un message d'échec ferait afficher une
            erreur sur un lancement réussi.
    """
    if not brut:
        return {}
    table: dict[int, str] = {}
    for ligne in brut.splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        if "=" not in ligne:
            raise ErreurConfiguration(
                tr("[{origine}] : codes_retour, ligne « {ligne} » : "
                   "format attendu « code = explication ».").format(origine=origine, ligne=ligne)
            )
        gauche, droite = ligne.split("=", 1)
        try:
            code = int(gauche.strip())
        except ValueError as erreur:
            raise ErreurConfiguration(
                tr("[{origine}] : codes_retour, « {code} » n'est pas "
                   "un nombre entier.").format(origine=origine, code=gauche.strip())
            ) from erreur
        if code == 0:
            raise ErreurConfiguration(
                tr("[{origine}] : codes_retour ne doit pas déclarer le code 0, "
                   "qui est le succès.").format(origine=origine)
            )
        table[code] = droite.strip()
    return table


def _substituer(valeur: str, connues: dict[str, str], origine: str) -> str:
    """Remplace les {variables} d'une valeur du .ini, en refusant les inconnues.

    Contrairement à hub_outils.resoudre, qui laisse une variable inconnue telle
    quelle pour la rendre visible dans la commande affichée, on échoue ici. Une
    variable d'environnement contenant « {RACINE}\\hm_cfg_files » ne produirait
    aucun message : le solveur dirait seulement qu'il ne trouve pas ses
    fichiers de configuration, ce qui est très long à diagnostiquer.

    Args:
        valeur  : texte brut lu dans le .ini.
        connues : substitutions disponibles à ce point de la lecture.
        origine : nom de section, pour le message d'erreur.

    Raises:
        ErreurConfiguration : une variable référencée n'est pas connue.
    """
    resultat = valeur
    for cle, remplacement in connues.items():
        resultat = resultat.replace("{" + cle + "}", remplacement)
    restant = re.search(r"\{([^{}]+)\}", resultat)
    if restant is not None:
        disponibles = ", ".join("{" + c + "}" for c in connues)
        raise ErreurConfiguration(
            tr("[{origine}] : la variable « {{{variable}}} » n'est pas définie. "
               "Ici, les variables disponibles sont : {disponibles}. "
               "Dans une section [environnement:...], une variable peut en outre "
               "réutiliser une variable déclarée PLUS HAUT dans la même section.").format(origine=origine, variable=restant.group(1), disponibles=disponibles)
        )
    return resultat


# Une valeur comme « E:Documents » porte un lecteur mais pas de racine. Sous
# Windows elle désigne le DOSSIER COURANT du lecteur E:, pas E:\Documents.
# C'est la faute de frappe la plus probable après l'ajout de {disque}, et la
# plus difficile à diagnostiquer : le chemin obtenu dépendrait de l'endroit
# d'où le programme a été lancé. On la refuse (I17).
_LECTEUR_SANS_RACINE = re.compile(r"^[A-Za-z]:(?![\\/])")

# I20 : hors Windows, l'antislash n'est pas un séparateur de dossiers. Variable
# de module (et non test de os.name dans la fonction) pour que les tests
# puissent exercer les deux comportements sur n'importe quel système.
_ANTISLASH_REFUSE = os.name != "nt"


def variables_de_chemin(chemin_ini: Path) -> dict[str, str]:
    """Variables de chemin dérivées de l'emplacement du .ini (I17).

    C'est le seul endroit du programme où l'on regarde OÙ est installé
    SimulHub. Tout le reste — racines, dossier des outils, environnements —
    s'exprime à partir de ces trois valeurs, ce qui rend l'installation
    indépendante de la lettre attribuée au disque amovible.

    Args:
        chemin_ini : chemin du fichier de configuration, déjà absolu.

    Returns:
        {"simulhub": dossier du .ini, "disque": lecteur SANS antislash final}.
        Sous un système sans lettres de lecteur, « disque » est une chaîne
        vide ; sur un chemin réseau, `Path.drive` rend « \\\\serveur\\partage »,
        ce qui reste utilisable tel quel.
    """
    chemin_ini = Path(chemin_ini)
    return {
        "simulhub": str(chemin_ini.parent),
        "disque": chemin_ini.drive,
    }


def _resoudre_chemin(brut: str, connues: dict[str, str], origine: str,
                     chemin_ini: Path) -> Path:
    """Transforme une valeur de chemin du .ini en Path absolu (I17).

    Trois cas, dans cet ordre :
      1. les {variables} sont remplacées, une variable inconnue est une erreur ;
      2. un lecteur sans racine (« E:Documents ») est refusé ;
      3. un chemin relatif est résolu depuis le dossier du .ini — ce qui rend
         l'installation déplaçable d'un bloc même sans variable.

    Le résultat n'est PAS résolu par `Path.resolve()` : la cible peut être un
    disque débranché, et resolve() sur un chemin inexistant reste correct mais
    dépend du dossier courant. La résolution finale est faite par le scan
    (I12), qui sait déjà tolérer une racine absente.
    """
    valeur = _substituer(brut, connues, origine).strip()
    if not valeur:
        raise ErreurConfiguration(tr("[{origine}] : chemin vide après substitution.").format(origine=origine))
    if _LECTEUR_SANS_RACINE.match(valeur):
        raise ErreurConfiguration(
            tr("[{origine}] : « {valeur} » porte une lettre de lecteur mais pas "
               "de racine. Sous Windows, cela désigne le dossier courant de ce "
               "lecteur et non sa racine. Écrivez « {lecteur}\\{reste} » "
               "— avec {{disque}}, l'antislash reste à écrire : "
               "{{disque}}\\Documents\\Simulations.").format(origine=origine, valeur=valeur, lecteur=valeur[:2], reste=valeur[2:])
        )
    if _ANTISLASH_REFUSE and "\\" in valeur:
        # I20 : sous Linux, l'antislash ferait partie du NOM du dossier. Le chemin
        # serait introuvable et l'arbre resterait vide sans erreur (I10).
        raise ErreurConfiguration(
            tr("[{origine}] : « {valeur} » contient un antislash. Sur ce système "
               "(Linux), l'antislash n'est pas un séparateur de dossiers : ce "
               "chemin serait introuvable et l'arbre des études resterait vide "
               "sans autre message. Écrivez le chemin avec « / », par exemple "
               "« /etudes ». {{disque}} est vide hors Windows.").format(origine=origine, valeur=valeur)
        )
    chemin = Path(valeur).expanduser()
    if not chemin.is_absolute():
        chemin = chemin_ini.parent / chemin
    return chemin


def _lire_environnements(lecteur: configparser.ConfigParser,
                         dossier_outils: Path,
                         variables_chemin: dict[str, str]) -> dict[str, Environnement]:
    """Construit les environnements déclarés dans le .ini (I14).

    Deux règles, toutes deux visibles dans le fichier :

    1. La clé PATH est TRAITEE A PART. Sa valeur est une liste de dossiers
       séparés par des points-virgules, qui seront ajoutés EN TETE du PATH
       hérité au moment du lancement. Le PATH n'est jamais remplacé : le
       remplacer priverait le processus de tout le reste du système.

    2. Une variable peut réutiliser {outils} et toute variable déclarée PLUS
       HAUT dans la même section. L'ordre est donc significatif — mais une
       référence en avant échoue ici même, avec un message, au lieu de laisser
       le solveur se plaindre plus tard de fichiers introuvables.

    Returns:
        Les environnements, valeurs déjà résolues en chemins absolus.
    """
    environnements: dict[str, Environnement] = {}
    for section in lecteur.sections():
        if not section.startswith("environnement:"):
            continue
        identifiant = section.split(":", 1)[1].strip()
        if identifiant in environnements:
            raise ErreurConfiguration(
                tr("Environnement déclaré deux fois : « {identifiant} ».").format(identifiant=identifiant)
            )

        # {outils}, {simulhub} et {disque} sont disponibles d'emblée (I17) ;
        # les variables déjà lues s'ajoutent au fur et à mesure, d'où l'ordre
        # significatif à l'intérieur de la section.
        connues: dict[str, str] = dict(variables_chemin)
        connues["outils"] = str(dossier_outils)
        variables: dict[str, str] = {}
        chemins: list[str] = []

        for cle, brut in lecteur.items(section):
            valeur = _substituer(brut.strip(), connues, section)
            if cle.upper() == "PATH":
                chemins.extend(d.strip() for d in valeur.split(";") if d.strip())
                # PATH n'entre pas dans `connues` : sa valeur finale dépend de
                # l'environnement du poste, inconnu au chargement.
                continue
            variables[cle] = valeur
            connues[cle] = valeur

        environnements[identifiant] = Environnement(
            identifiant=identifiant,
            variables=variables,
            chemins=tuple(chemins),
        )
    return environnements


def _en_entier(valeur: str, section: str, cle: str) -> int:
    """Entier d'un réglage, ou ErreurConfiguration lisible (VERSION 4.7).

    Avant la 4.7, int() levait un ValueError brut : sans conséquence tant que
    seul le livré portait ces valeurs, mais un réglage personnel mal saisi
    (« trois ») dans le fichier local doit donner le même message clair que
    toute autre erreur de configuration.
    """
    try:
        return int(str(valeur).strip())
    except ValueError as erreur:
        raise ErreurConfiguration(
            tr("[{section}] {cle} = « {valeur} » : un nombre entier est attendu.").format(section=section, cle=cle, valeur=valeur)
        ) from erreur


def chemin_fichier_local(chemin_ini: Path, valeur: str) -> Path | None:
    """Chemin du fichier local de surcharge déclaré par le livré (I22).

    Args:
        chemin_ini : le .ini livré, chemin absolu.
        valeur     : texte de [general] fichier_local, éventuellement vide.

    Returns:
        None si la valeur est vide (pas de fichier local), sinon le fichier,
        dans le dossier du .ini.

    Raises:
        ErreurConfiguration : la valeur n'est pas un simple nom de fichier.
            Un chemin ferait sortir les réglages personnels du dossier de
            SimulHub, et une mise à jour ne saurait plus où les trouver.
    """
    valeur = (valeur or "").strip()
    if not valeur:
        return None
    if "/" in valeur or "\\" in valeur or valeur in (".", ".."):
        raise ErreurConfiguration(
            tr("[general] fichier_local = « {valeur} » : un simple nom de fichier "
               "est attendu (il est cherché à côté de {nom_ini}).").format(valeur=valeur, nom_ini=chemin_ini.name)
        )
    return chemin_ini.parent / valeur


def _appliquer_fichier_local(lecteur: configparser.ConfigParser,
                             chemin_local: Path) -> list[str]:
    """Fusionne le fichier local dans le lecteur du livré (I22, a à d).

    Returns:
        Les avertissements non bloquants (sections ignorées).

    Raises:
        ErreurConfiguration : fichier local illisible ou mal formé. On ne
            démarre pas en ignorant en silence les réglages de l'utilisateur :
            ses racines disparaîtraient de l'arbre sans explication.
    """
    avertissements: list[str] = []
    if not chemin_local.is_file():
        return avertissements
    local = configparser.ConfigParser(interpolation=None)
    local.optionxform = str
    try:
        lu = local.read(chemin_local, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError) as erreur:
        raise ErreurConfiguration(
            tr("Réglages personnels illisibles ({fichier}) : {erreur}").format(fichier=chemin_local.name, erreur=erreur)
        ) from erreur
    if not lu:
        raise ErreurConfiguration(
            tr("Réglages personnels illisibles : {fichier}").format(fichier=chemin_local)
        )
    for section in local.sections():
        if not lecteur.has_section(section):
            # c) section renommée ou retirée par une mise à jour.
            avertissements.append(
                tr("{fichier} : section [{section}] inconnue de la configuration "
                   "livrée, ignorée.").format(fichier=chemin_local.name, section=section)
            )
            continue
        if section == "racines":
            # b) remplacement entier, dans l'ordre du fichier local.
            lecteur.remove_section("racines")
            lecteur.add_section("racines")
        for cle, valeur in local.items(section, raw=True):
            if section == "general" and cle == "fichier_local":
                # d) n'a de sens que dans le livré.
                avertissements.append(
                    tr("{fichier} : la clé fichier_local n'est lue que dans le "
                       "fichier livré, ignorée.").format(fichier=chemin_local.name)
                )
                continue
            lecteur.set(section, cle, valeur)
    return avertissements


def charger_configuration(chemin_ini: str | Path, langue: str | None = None,
                          avec_local: bool = True) -> Configuration:
    """Lit et valide hub_config.ini.

    `avec_local` (VERSION 4.7, I22) : False lit le livré SEUL, sans les
    réglages personnels. Sert aux tests du .ini livré (ils ne doivent pas
    dépendre des réglages du poste qui les lance) et à la vérification d'une
    nouvelle version avant mise à jour. `chemin_local` reste renseigné.

    `langue` choisit les libellés affichés (I21) : par défaut, la langue en
    service (hub_langue.langue_courante()), d'où l'obligation d'installer la
    langue AVANT de charger la configuration.

    Lève ErreurConfiguration en cas de fichier absent, de section mal formée,
    d'expression régulière invalide, ou de référence croisée cassée (une étape
    vers une phase inconnue, une phase vers une branche inconnue, une étape vers
    un outil inconnu). On préfère échouer bruyamment au démarrage plutôt que de
    découvrir une règle cassée au milieu d'un scan.
    """
    if langue is None:
        langue = hub_langue.langue_courante()
    chemin_ini = Path(chemin_ini).expanduser().resolve()
    if not chemin_ini.is_file():
        raise ErreurConfiguration(tr("Fichier de configuration introuvable : {chemin_ini}").format(chemin_ini=chemin_ini))

    # interpolation=None est indispensable : les motifs contiennent des « % »
    # (quantificateurs, classes) et des accolades que configparser tenterait
    # sinon d'interpréter comme des variables à substituer.
    lecteur = configparser.ConfigParser(interpolation=None)
    lecteur.optionxform = str  # on conserve la casse des clés
    try:
        lu = lecteur.read(chemin_ini, encoding="utf-8")
    except configparser.Error as erreur:
        raise ErreurConfiguration(tr("Configuration illisible : {erreur}").format(erreur=erreur)) from erreur
    if not lu:
        raise ErreurConfiguration(tr("Configuration illisible : {chemin_ini}").format(chemin_ini=chemin_ini))

    # --- fichier local de surcharge (I22) ------------------------------------
    # Lu AVANT toute interprétation : toutes les valeurs qui suivent sont donc
    # déjà les valeurs effectives, validées par le même code que le livré.
    chemin_local = None
    if lecteur.has_section("general"):
        chemin_local = chemin_fichier_local(
            chemin_ini, lecteur["general"].get("fichier_local", ""))
    avertissements: list[str] = []
    if chemin_local is not None and avec_local:
        avertissements = _appliquer_fichier_local(lecteur, chemin_local)

    # --- section [general] ---------------------------------------------------
    general = lecteur["general"] if lecteur.has_section("general") else {}
    profondeur_etude = _en_entier(general.get("profondeur_etude", "3"),
                                  "general", "profondeur_etude")
    dossiers_ignores = {d.lower() for d in _en_liste(general.get("dossiers_ignores"))}
    prefixe_ignore = general.get("prefixe_ignore", "_").strip()
    dossiers_livres = _en_liste(general.get("dossiers_livres"))

    # Variables de chemin disponibles dans tout le fichier (I17). Calculées
    # ici, une fois, à partir du chemin RÉEL du .ini : c'est ce qui rend
    # l'installation indépendante de la lettre du disque amovible.
    variables_chemin = variables_de_chemin(chemin_ini)

    # Le dossier des outils est relatif au .ini, donc au dossier SimulHub.
    # C'est ce qui rend l'installation déplaçable d'un bloc : aucun chemin de
    # machine n'a besoin d'apparaître dans les commandes.
    valeur_outils = general.get("dossier_outils", "outils").strip()
    dossier_outils = _resoudre_chemin(valeur_outils, variables_chemin,
                                      "general", chemin_ini)

    # --- section [etat] ------------------------------------------------------
    # Lu ici pour que toute la configuration reste centralisée (I9), utilisé par
    # hub_etat.py. Le cœur ne s'en sert pas lui-même.
    etat = lecteur["etat"] if lecteur.has_section("etat") else {}
    dossier_etat = etat.get("dossier", "_simulhub").strip()
    fichier_etat = etat.get("fichier", "etat.json").strip()
    if prefixe_ignore and not dossier_etat.startswith(prefixe_ignore):
        raise ErreurConfiguration(
            tr("[etat] dossier = « {dossier_etat} » ne commence pas par le préfixe "
               "d'exclusion « {prefixe_ignore} » : les fichiers d'état "
               "apparaîtraient comme des fichiers d'étude.").format(dossier_etat=dossier_etat, prefixe_ignore=prefixe_ignore)
        )

    # --- section [mise_a_jour] (VERSION 4.9) ---------------------------------
    # Lue ici pour que toute la configuration reste centralisée (I9), utilisée
    # par hub_maj. Les motifs protégés s'écrivent sur plusieurs lignes :
    # configparser rend alors des sauts de ligne, traités comme des virgules.
    maj = lecteur["mise_a_jour"] if lecteur.has_section("mise_a_jour") else {}
    maj_depot = maj.get("depot", "").strip()
    maj_canal = maj.get("canal", "stable").strip().lower() or "stable"
    if maj_canal not in CANAUX_MAJ:
        raise ErreurConfiguration(
            tr("[mise_a_jour] canal = « {canal} » : valeurs acceptées : {liste}.").format(canal=maj_canal, liste=", ".join(CANAUX_MAJ)))
    maj_proteges = _en_liste(maj.get("proteges", "").replace("\n", ","))
    maj_facultatifs = _en_liste(maj.get("facultatifs", "").replace("\n", ","))

    # --- sections [telechargement:<dossier>] (VERSION 4.14, I26) --------------
    telechargements: dict[str, Telechargement] = {}
    for section in lecteur.sections():
        if not section.startswith("telechargement:"):
            continue
        dossier = section.split(":", 1)[1].strip()
        depot = lecteur[section].get("depot", "").strip()
        fichier = lecteur[section].get("fichier", "").strip()
        if not dossier or not re.fullmatch(r"[\w-]+/(?!\.+$)[\w.-]+", depot, re.ASCII) \
                or not re.fullmatch(r"\w[\w.-]*", fichier, re.ASCII):
            raise ErreurConfiguration(
                tr("[{section}] : depot = propriétaire/nom et fichier = nom du fichier joint à la release sont attendus.").format(section=section))
        telechargements[dossier.lower()] = Telechargement(dossier, depot, fichier)

    # --- section [modele_simulhub] (VERSION 4.12, I25) ------------------------
    ms = lecteur["modele_simulhub"] if lecteur.has_section("modele_simulhub") else {}
    modele_extension = ms.get("extension", ".shm").strip().lower() or ".shm"
    if not re.fullmatch(r"\.[a-z0-9]+", modele_extension):
        raise ErreurConfiguration(
            tr("[modele_simulhub] extension = « {extension} » : un point suivi de lettres ou de chiffres est attendu (exemple : .shm).").format(extension=modele_extension))
    modele_dossier_cao = ms.get("dossier_cao", "geometrie").strip()
    modele_dossier = ms.get("dossier_modele", "modele").strip()
    modele_nom_maillage = ms.get("nom_maillage", "{base}.inp").strip() or "{base}.inp"
    if "{base}" not in modele_nom_maillage or not modele_nom_maillage.lower().endswith(".inp") \
            or any(c in modele_nom_maillage for c in "/\\"):
        raise ErreurConfiguration(
            tr("[modele_simulhub] nom_maillage = « {nom} » : un nom de fichier avec {{base}} et finissant par .inp est attendu.").format(nom=modele_nom_maillage))

    # --- section [interface] -------------------------------------------------
    # Seul réglage purement visuel de la configuration. Il est ici et non dans
    # hub_gui.py pour que toute la configuration reste dans un seul fichier
    # (I9), et parce que le bon seuil dépend des habitudes de l'utilisateur :
    # une étude peut produire 480 fichiers d'animation.
    interface = lecteur["interface"] if lecteur.has_section("interface") else {}
    seuil_repli = _en_entier(interface.get("seuil_repli", "8"),
                             "interface", "seuil_repli")

    # --- section [nouvelle_etude] --------------------------------------------
    sous_dossiers_etude: list[str] = []
    if lecteur.has_section("nouvelle_etude"):
        sous_dossiers_etude = _en_liste(lecteur["nouvelle_etude"].get("sous_dossiers"))

    # --- section [racines] ---------------------------------------------------
    # Les clés ne servent qu'à numéroter, seules les valeurs comptent. Les
    # racines inexistantes ne sont pas une erreur bloquante : un disque externe
    # peut être débranché. Elles seront simplement signalées au scan.
    #
    # I17 : le TEXTE BRUT est conservé à côté du chemin résolu. L'interface
    # doit afficher et réécrire le brut ; afficher le résolu et l'enregistrer
    # remplacerait « {disque}\\Documents » par « E:\\Documents » au premier
    # passage dans les réglages, et la portabilité serait perdue en silence.
    racines: list[Path] = []
    racines_brutes: list[str] = []
    if lecteur.has_section("racines"):
        for _, valeur in lecteur.items("racines"):
            valeur = valeur.strip()
            if valeur:
                racines.append(_resoudre_chemin(valeur, variables_chemin,
                                                "racines", chemin_ini))
                racines_brutes.append(valeur)

    # --- sections [branche:...] et [phase:...] -------------------------------
    branches = _lire_branches(lecteur, langue)
    phases = _lire_phases(lecteur, branches, langue)
    phases_connues = {p.identifiant for p in phases}

    # --- sections [etape:xxx] ------------------------------------------------
    etapes: list[Etape] = []
    for section in lecteur.sections():
        if not section.startswith("etape:"):
            continue
        identifiant = section.split(":", 1)[1].strip()
        bloc = lecteur[section]
        motif = bloc.get("motif", "").strip()
        if not motif:
            raise ErreurConfiguration(tr("[{section}] : champ « motif » manquant.").format(section=section))
        try:
            # re.IGNORECASE : Windows ne distingue pas la casse des extensions,
            # et on rencontre aussi bien .RAD que .rad selon les outils.
            regex = re.compile(motif, re.IGNORECASE)
        except re.error as erreur:
            raise ErreurConfiguration(
                tr("[{section}] : expression régulière invalide « {motif} » ({erreur}).").format(section=section, motif=motif, erreur=erreur)
            ) from erreur

        # I8 : entrées et sorties sont déclarées séparément, pour qu'une phase
        # puisse afficher ce qu'elle consomme ET ce qu'elle produit.
        # `phases` reste accepté comme synonyme d'`entree_de`, pour ne pas
        # casser une configuration écrite avant la version 3.3.
        entrees_etape = _en_liste(bloc.get("entree_de") or bloc.get("phases"))
        sorties_etape = _en_liste(bloc.get("sortie_de"))
        for role, liste in (("entree_de", entrees_etape), ("sortie_de", sorties_etape)):
            for identifiant_phase in liste:
                if identifiant_phase not in phases_connues:
                    raise ErreurConfiguration(
                        tr("[{section}] : {role} référence la phase "
                           "« {identifiant_phase} », qui n'est déclarée nulle part.").format(section=section, role=role, identifiant_phase=identifiant_phase)
                    )
        # I24 : page de bureau qui propose ces fichiers.
        page = bloc.get("page", "").strip().lower()
        if page and page not in PAGES_ETAPE:
            raise ErreurConfiguration(
                tr("[{section}] : page = « {page} » inconnue. Valeurs acceptées : {liste}.")
                .format(section=section, page=page, liste=", ".join(PAGES_ETAPE)))
        masquer = _en_booleen(bloc.get("masquer_en_sortie", "non"))
        if masquer and not sorties_etape:
            raise ErreurConfiguration(
                tr("[{section}] : masquer_en_sortie n'a de sens qu'avec sortie_de.").format(section=section)
            )

        etapes.append(
            Etape(
                identifiant=identifiant,
                libelle=_libelle(bloc, identifiant, langue),
                motif=motif,
                regex=regex,
                ordre=int(bloc.get("ordre", "100")),
                depart=_en_booleen(bloc.get("depart", "non")),
                entrees=tuple(entrees_etape),
                sorties=tuple(sorties_etape),
                masquer_en_sortie=masquer,
                outil_defaut=bloc.get("outil_defaut", "").strip(),
                page=page,
            )
        )
    if not etapes:
        raise ErreurConfiguration(tr("Aucune section [etape:...] dans la configuration."))

    # Tri unique et central : partout ailleurs, on suppose la liste déjà
    # ordonnée (I5). Le second critère (identifiant) rend le tri déterministe
    # quand deux étapes ont le même ordre.
    etapes.sort(key=lambda e: (e.ordre, e.identifiant))

    # --- sections [environnement:xxx] ----------------------------------------
    # Lues AVANT les outils : un outil peut référencer un environnement, et on
    # veut refuser une référence cassée dès le chargement.
    environnements = _lire_environnements(lecteur, dossier_outils, variables_chemin)

    # --- sections [outil:xxx] ------------------------------------------------
    outils: dict[str, Outil] = {}
    for section in lecteur.sections():
        if not section.startswith("outil:"):
            continue
        identifiant = section.split(":", 1)[1].strip()
        bloc = lecteur[section]
        commande = bloc.get("commande", "").strip()
        if not commande:
            raise ErreurConfiguration(tr("[{section}] : champ « commande » manquant.").format(section=section))
        nom_environnement = bloc.get("environnement", "").strip()
        if nom_environnement and nom_environnement not in environnements:
            raise ErreurConfiguration(
                tr("[{section}] référence l'environnement « {nom_environnement} », "
                   "qui n'est déclaré nulle part.").format(section=section, nom_environnement=nom_environnement)
            )
        mode_entree = bloc.get("entree", ENTREE_FICHIER).strip().lower()
        if mode_entree not in ENTREES_VALIDES:
            raise ErreurConfiguration(
                tr("[{section}] : entree = « {mode_entree} » inconnu. "
                   "Valeurs acceptées : {liste}.").format(section=section, mode_entree=mode_entree, liste=', '.join(ENTREES_VALIDES))
            )
        mode_sortie = bloc.get("sortie", SORTIE_FICHIER).strip().lower()
        if mode_sortie not in SORTIES_VALIDES:
            raise ErreurConfiguration(
                tr("[{section}] : sortie = « {mode_sortie} » inconnu. "
                   "Valeurs acceptées : {liste}.").format(section=section, mode_sortie=mode_sortie, liste=', '.join(SORTIES_VALIDES))
            )
        extension = bloc.get("extension_sortie", "").strip()
        # Les deux contrôles vont dans les deux sens : une extension manquante
        # empêcherait de nommer le fichier, une extension inutile laisserait
        # croire qu'on a réglé quelque chose qui ne sera jamais lu.
        if mode_sortie in SORTIES_NOMMEES and not extension:
            raise ErreurConfiguration(
                tr("[{section}] : sortie = {mode_sortie} demande « extension_sortie », "
                   "puisque c'est SimulHub qui nomme le fichier produit.").format(section=section, mode_sortie=mode_sortie)
            )
        if mode_sortie == SORTIE_FICHIER and extension:
            raise ErreurConfiguration(
                tr("[{section}] : « extension_sortie » n'a pas de sens avec "
                   "sortie = {mode}, où l'outil nomme son fichier lui-même.").format(section=section, mode=SORTIE_FICHIER)
            )
        if extension and not extension.startswith("."):
            raise ErreurConfiguration(
                tr("[{section}] : extension_sortie = « {extension} » doit commencer "
                   "par un point.").format(section=section, extension=extension)
            )
        # Une commande en mode « argument » qui n'utilise aucune des variables
        # de sortie écrirait n'importe où : on le refuse au chargement plutôt
        # que de laisser l'outil décider tout seul.
        if mode_sortie == SORTIE_ARGUMENT and not any(
            marque in commande
            for marque in ("{sortie}", "{dossier_sortie}", "{nom_sortie}")
        ):
            raise ErreurConfiguration(
                tr("[{section}] : sortie = {mode} demande que la commande "
                   "utilise {{sortie}}, ou {{dossier_sortie}} et {{nom_sortie}}. "
                   "Sans quoi le chemin calculé par SimulHub ne parviendrait pas "
                   "à l'outil.").format(section=section, mode=SORTIE_ARGUMENT)
            )

        # I19 : un outil interne inconnu est refusé, jamais remplacé en
        # silence par un lancement de la commande.
        interne = bloc.get("interne", "").strip()
        if interne and interne not in OUTILS_INTERNES:
            raise ErreurConfiguration(
                tr("[{section}] : interne = « {interne} » inconnu. Valeurs acceptées : "
                   "{liste}.").format(section=section, interne=interne, liste=', '.join(OUTILS_INTERNES))
            )

        outils[identifiant] = Outil(
            identifiant=identifiant,
            libelle=_libelle(bloc, identifiant, langue),
            commande=commande,
            environnement=nom_environnement,
            option_ecrasement=bloc.get("option_ecrasement", "").strip(),
            entree=mode_entree,
            sortie=mode_sortie,
            extension_sortie=extension,
            sous_dossier_sortie=bloc.get("sous_dossier_sortie", "").strip(),
            parallelisable=_en_booleen(bloc.get("parallelisable", "non")),
            # I21 : `codes_retour_<langue>` remplace la table ENTIÈRE quand il
            # est écrit (pas de mélange de deux langues dans les messages).
            codes_retour=_lire_codes_retour(
                (bloc.get(f"codes_retour_{langue}") if langue != hub_langue.LANGUE_SOURCE
                 else None) or bloc.get("codes_retour"), section),
            interne=interne,
            conserver=_lire_fichiers_conserves(bloc.get("conserver"), section),
        )

    # Une phase qui lance un outil doit référencer un outil déclaré. Même
    # raison que pour les étapes : mieux vaut échouer au démarrage qu'afficher
    # un bouton qui ne fera rien.
    connues_phases = {p.identifiant for p in phases}
    for phase in phases:
        for suivante in phase.enchainer:
            if suivante not in connues_phases:
                raise ErreurConfiguration(
                    tr("[phase:{identifiant}] : enchainer référence la phase "
                       "« {suivante} », qui n'est déclarée nulle part.").format(identifiant=phase.identifiant, suivante=suivante)
                )
            if suivante == phase.identifiant:
                raise ErreurConfiguration(
                    tr("[phase:{identifiant}] : une phase ne peut pas "
                       "s'enchaîner à elle-même.").format(identifiant=phase.identifiant)
                )
    for phase in phases:
        # `outils` contient déjà `outil` (mis en tête à la lecture), donc ce
        # seul parcours valide les deux clés.
        for identifiant_outil in phase.outils:
            if identifiant_outil not in outils:
                raise ErreurConfiguration(
                    tr("[phase:{identifiant}] référence l'outil "
                       "« {identifiant_outil} », qui n'est déclaré nulle part.").format(identifiant=phase.identifiant, identifiant_outil=identifiant_outil)
                )
        # Deux outils interchangeables doivent rester interchangeables : si
        # l'un range ses sorties dans resultats/vtk et l'autre nulle part,
        # basculer de l'un à l'autre déplacerait les résultats sans prévenir.
        # On n'impose PAS l'égalité des sous-dossiers ni des extensions — ils
        # diffèrent légitimement, .vtk contre .vtkhdf — mais on impose que
        # chacun sache où il écrit.
        if len(phase.outils) > 1:
            sans_rangement = [
                i for i in phase.outils
                if outils[i].sortie in SORTIES_NOMMEES
                and not outils[i].sous_dossier_sortie
            ]
            if sans_rangement and len(sans_rangement) != len(phase.outils):
                raise ErreurConfiguration(
                    tr("[phase:{identifiant}] : les outils "
                       "{liste} sont interchangeables, mais "
                       "{sans_rangement} ne déclare(nt) pas de "
                       "« sous_dossier_sortie » alors que les autres si. "
                       "Changer d'outil déplacerait les résultats sans prévenir.").format(identifiant=phase.identifiant, liste=', '.join(phase.outils), sans_rangement=', '.join(sans_rangement))
                )

    # Vérification croisée : une étape ne doit pas référencer un outil absent.
    # Mieux vaut le dire au démarrage que sur un double-clic silencieux.
    for etape in etapes:
        if (etape.outil_defaut
                and etape.outil_defaut != OUTIL_SYSTEME
                and etape.outil_defaut not in outils):
            raise ErreurConfiguration(
                tr("[etape:{identifiant}] référence l'outil « {outil_defaut} », "
                   "qui n'est déclaré nulle part.").format(identifiant=etape.identifiant, outil_defaut=etape.outil_defaut)
            )

    return Configuration(
        chemin_ini=chemin_ini,
        racines=racines,
        etapes=etapes,
        branches=branches,
        phases=phases,
        outils=outils,
        environnements=environnements,
        profondeur_etude=profondeur_etude,
        dossiers_ignores=dossiers_ignores,
        prefixe_ignore=prefixe_ignore,
        sous_dossiers_etude=sous_dossiers_etude,
        dossier_outils=dossier_outils,
        dossier_etat=dossier_etat,
        fichier_etat=fichier_etat,
        seuil_repli=seuil_repli,
        racines_brutes=racines_brutes,
        chemin_local=chemin_local,
        avertissements=avertissements,
        dossiers_livres=dossiers_livres,
        maj_depot=maj_depot,
        maj_canal=maj_canal,
        maj_proteges=maj_proteges,
        maj_facultatifs=maj_facultatifs,
        telechargements=telechargements,
        modele_extension=modele_extension,
        modele_dossier_cao=modele_dossier_cao,
        modele_dossier=modele_dossier,
        modele_nom_maillage=modele_nom_maillage,
    )


def chemin_maillage_simulhub(config: Configuration, chemin_modele: str | Path) -> Path:
    """Chemin du .inp du mailleur, à côté du fichier modèle (I25, 4.13)."""
    chemin_modele = Path(chemin_modele)
    return chemin_modele.parent / config.modele_nom_maillage.replace("{base}", chemin_modele.stem)


def chemin_modele_simulhub(config: Configuration, chemin_cao: str | Path) -> Path:
    """Chemin du fichier modèle SimulHub d'une CAO (I25), sans rien créer.

    `geometrie/x.step` d'une étude -> `modele/x.shm` ; une CAO rangée ailleurs
    -> `x.shm` à côté d'elle. Avec dossier_cao ou dossier_modele vide, le
    fichier modèle est toujours à côté de la CAO."""
    chemin_cao = Path(chemin_cao)
    nom = chemin_cao.stem + config.modele_extension
    parent = chemin_cao.parent
    if (config.modele_dossier_cao and config.modele_dossier
            and parent.name.lower() == config.modele_dossier_cao.lower()):
        return parent.parent / config.modele_dossier / nom
    return parent / nom


# =============================================================================
# Classement d'un fichier
# =============================================================================

def classer(nom_fichier: str, etapes: Iterable[Etape]) -> tuple[str, str, str | None]:
    """Détermine l'étape, le nom de base et l'index d'un fichier, d'après son nom.

    Le classement se fait sur le NOM seul, jamais sur le contenu (I7) : c'est
    instantané, et suffisant pour les conventions de nommage d'OpenRADIOSS.

    Args:
        nom_fichier : nom simple, extension comprise (« essai_0001.rad »).
        etapes      : étapes DEJA triées par ordre croissant (I5).

    Returns:
        (identifiant_etape, base, index)
        - identifiant_etape vaut ETAPE_NON_CLASSE si aucune règle ne correspond ;
        - base alimente la variable {base} des commandes ; depuis la suppression
          des variantes, elle ne sert plus à regrouper quoi que ce soit ;
        - index est le numéro extrait quand la règle définit un groupe
          (?P<index>...), sinon None.
    """
    for etape in etapes:
        correspondance = etape.regex.fullmatch(nom_fichier)
        if correspondance is None:
            continue
        groupes = correspondance.groupdict()
        base = groupes.get("base") or Path(nom_fichier).stem
        return etape.identifiant, base, groupes.get("index")
    return ETAPE_NON_CLASSE, Path(nom_fichier).stem, None


# =============================================================================
# Parcours du disque
# =============================================================================

def _lister_dossier(dossier: Path, journal: list[str]) -> tuple[list[Path], list[Path]]:
    """Retourne (sous-dossiers, fichiers) d'un dossier, en absorbant les erreurs.

    I10 : un dossier illisible produit une ligne de journal et une liste vide,
    jamais une exception qui remonterait jusqu'à l'interface.
    """
    sous_dossiers: list[Path] = []
    fichiers: list[Path] = []
    try:
        with os.scandir(dossier) as entrees:
            for entree in entrees:
                try:
                    if entree.is_dir(follow_symlinks=False):
                        sous_dossiers.append(Path(entree.path))
                    elif entree.is_file(follow_symlinks=False):
                        fichiers.append(Path(entree.path))
                except OSError as erreur:
                    journal.append(tr("Entrée ignorée : {entree} ({erreur})").format(entree=entree.path, erreur=erreur))
    except OSError as erreur:
        journal.append(tr("Dossier illisible : {dossier} ({erreur})").format(dossier=dossier, erreur=erreur))
    return sous_dossiers, fichiers


def _est_ignore(dossier: Path, config: Configuration) -> bool:
    """Vrai si ce dossier ne doit pas être parcouru du tout.

    Deux mécanismes, tous deux dans le .ini :
      - un nom exact listé dans `dossiers_ignores` ;
      - un nom commençant par `prefixe_ignore` (« _ » par défaut). C'est le
        moyen de ranger des archives ou des brouillons sans qu'ils deviennent
        des projets ou des études par leur seule position (I3). C'est aussi ce
        qui rend invisible le dossier d'état écrit par hub_etat.py.
    """
    nom = dossier.name
    if nom.lower() in config.dossiers_ignores:
        return True
    return bool(config.prefixe_ignore) and nom.startswith(config.prefixe_ignore)


def _classer_dans(porteur: _PorteurDeFichiers, chemins: Iterable[Path],
                  config: Configuration, dossier_reference: Path,
                  journal: list[str]) -> None:
    """Classe une liste de fichiers et les ajoute au porteur (étude ou projet).

    `dossier_reference` est le dossier de l'étude ou du projet ; il sert à
    calculer le sous-chemin affiché de chaque fichier.
    """
    for chemin in chemins:
        identifiant_etape, base, index = classer(chemin.name, config.etapes)
        try:
            infos = chemin.stat()
        except OSError as erreur:
            # Cas courant : fichier en cours d'écriture par le moteur, ou
            # supprimé entre le scandir et le stat.
            journal.append(tr("Fichier ignoré : {chemin} ({erreur})").format(chemin=chemin, erreur=erreur))
            continue
        # Sous-dossier relatif, en séparateurs « / » pour rester lisible et
        # identique quel que soit le système.
        relatif = chemin.parent.relative_to(dossier_reference)
        sous_chemin = "" if relatif == Path(".") else relatif.as_posix()
        porteur.ajouter(
            Fichier(
                chemin=chemin,
                etape=identifiant_etape,
                base=base,
                index=index,
                taille=infos.st_size,
                horodatage=infos.st_mtime,
                sous_chemin=sous_chemin,
            )
        )


def _construire_etude(dossier: Path, nom_projet: str, config: Configuration,
                      journal: list[str]) -> Etude:
    """Construit une étude en absorbant tous ses sous-dossiers (I4).

    Le parcours est itératif (pile explicite) plutôt que récursif : la
    profondeur est bornée par config.profondeur_etude, et une arborescence
    inattendue ne peut pas faire déborder la pile d'appels.

    Retourne TOUJOURS une Etude, jamais None : l'existence d'une étude est
    décidée par sa position, pas par son contenu (I3).
    """
    etude = Etude(chemin=dossier, nom_projet=nom_projet)

    a_visiter: list[tuple[Path, int]] = [(dossier, 0)]
    while a_visiter:
        courant, profondeur = a_visiter.pop()
        sous_dossiers, fichiers = _lister_dossier(courant, journal)
        _classer_dans(etude, fichiers, config, dossier, journal)

        if profondeur < config.profondeur_etude:
            for sous_dossier in sous_dossiers:
                if _est_ignore(sous_dossier, config):
                    continue
                a_visiter.append((sous_dossier, profondeur + 1))
        elif sous_dossiers:
            # Signalé plutôt que silencieux : sans ce message, des fichiers
            # réels seraient absents de l'interface sans qu'on sache pourquoi.
            journal.append(
                tr("Profondeur maximale atteinte, sous-dossiers non explorés : {courant}").format(courant=courant)
            )
    return etude


def _construire_projet(dossier: Path, config: Configuration,
                       journal: list[str]) -> Projet:
    """Construit un projet : ses fichiers propres, puis ses études (I3, I4)."""
    projet = Projet(chemin=dossier)
    sous_dossiers, fichiers = _lister_dossier(dossier, journal)

    # Fichiers posés directement dans le projet : géométrie partagée, notes.
    # Ils appartiennent au projet et à aucune étude.
    _classer_dans(projet, fichiers, config, dossier, journal)

    for sous_dossier in sorted(sous_dossiers):
        if _est_ignore(sous_dossier, config):
            continue
        projet.etudes.append(
            _construire_etude(sous_dossier, projet.nom, config, journal)
        )

    projet.etudes.sort(key=lambda e: e.horodatage, reverse=True)
    return projet


def scanner(config: Configuration,
            journal: list[str] | None = None) -> tuple[list[Projet], list[str]]:
    """Parcourt toutes les racines et retourne les projets trouvés.

    Structure attendue, et seule reconnue (I3) :
        racine / projet / étude / (sous-dossiers libres)

    Returns:
        (projets triés du plus récent au plus ancien, journal des anomalies).
        Le journal est toujours retourné, même vide : l'interface l'affiche pour
        que les dossiers ignorés restent visibles.
    """
    if journal is None:
        journal = []
    projets: list[Projet] = []

    for racine in config.racines:
        racine = racine.expanduser()
        if not racine.is_dir():
            journal.append(tr("Racine introuvable, ignorée : {racine}").format(racine=racine))
            continue
        racine = racine.resolve()  # I12

        sous_dossiers, fichiers = _lister_dossier(racine, journal)

        # I4 : un fichier posé à la racine n'appartient à aucun projet. On ne
        # lui invente pas un propriétaire, on le signale.
        for chemin in fichiers:
            journal.append(tr("Fichier hors projet, ignoré : {chemin}").format(chemin=chemin))

        for sous_dossier in sorted(sous_dossiers):
            if _est_ignore(sous_dossier, config):
                continue
            projets.append(_construire_projet(sous_dossier, config, journal))

    projets.sort(key=lambda p: p.horodatage, reverse=True)
    return projets, journal


def empreinte_scan(projets: Iterable[Projet]) -> frozenset:
    """Ce que contient un scan, sans les tailles, les dates ni l'ordre.

    Deux scans de même empreinte montrent les mêmes projets, études et
    fichiers, rangés dans les mêmes étapes. L'interface s'en sert pour ne pas
    reconstruire l'affichage à chaque scan automatique : pendant un calcul, un
    listing grossit sans arrêt alors qu'aucun fichier n'apparaît.
    """
    elements: set[tuple] = set()
    for projet in projets:
        elements.add(("projet", projet.chemin))
        elements.update(("fichier", f.chemin, f.etape) for f in projet.fichiers)
        for etude in projet.etudes:
            elements.add(("etude", etude.chemin))
            elements.update(("fichier", f.chemin, f.etape) for f in etude.fichiers)
    return frozenset(elements)


def toutes_les_etudes(projets: Iterable[Projet]) -> list[Etude]:
    """Aplatit les projets en une liste d'études, triée de la plus récente.

    Commodité pour l'interface, qui peut avoir besoin d'une liste plate en plus
    de l'arborescence par projet.
    """
    etudes = [etude for projet in projets for etude in projet.etudes]
    etudes.sort(key=lambda e: e.horodatage, reverse=True)
    return etudes
