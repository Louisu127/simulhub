"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — paquet radcoeur
================================================================================

VERSION : 1.7 (2026-12-19 : rad_edition 0.6, groupe et surface d'une sélection ED17–ED19) ;
          1.6 (2026-12-19 : rad_edition 0.5, conditions ED14–ED16) ;
          1.5 (2026-12-19 : rad_edition 0.4, inventaire par type ED13) ;
          1.4 (2026-12-19 : rad_ressources 0.3, empreinte RS5) ;
          1.3 (2026-12-18 : contacts dans rad_edition et rad_ressources, lot 6c) ;
          1.2 (2026-12-18 : rad_config et rad_ressources, lot 6b) ;
          1.1 (2026-12-18 : rad_edition, lot 6a) ; 1.0 (2026-12-18, chantier R)

RÔLE DU PAQUET
--------------
Le cœur sans Qt de RadEdit, partagé par RadEdit et par SimulHub (décision de
Louis du 2026-12-16 : cœur partagé, RadEdit passe « Legacy »). Il contient
tout ce qu'il faut pour lire, comprendre, composer et ÉCRIRE un .rad :

    rad_cartes.py      description du langage, lue dans les .cfg d'OpenRADIOSS
    rad_deck.py        découpe d'un .rad en cartes, associées au catalogue
    rad_fichier.py     seul module qui lit et écrit un .rad (F1–F6)
    rad_unites.py      codes d'unités, lecture de /BEGIN, conversion
    rad_insertion.py   mise en colonnes, composition d'une carte
    rad_materiaux.py   schéma des lois et bibliothèque de matériaux
    rad_contacts.py    recettes et bibliothèque de contacts
    rad_edition.py     (1.1, lot 6a) modifier un starter depuis la page Modèle de
                       SimulHub ; original dans _inp2rad (ED1–ED12)
    rad_config.py      (1.2, lot 6b) lit outils/RadEdit/rad_config.ini (N1–N6),
                       pour RadEdit et SimulHub
    rad_ressources.py  (1.2, lot 6b) réglages, catalogue, schéma et bibliothèque
                       de matériaux et de contacts chargés pour SimulHub, sans exception, empreinte d'une bibliothèque (RS1–RS5)
    rad_materiaux_lois.toml  schéma livré des lois de matériaux
    rad_contacts_types.toml  types de contact courants proposés (M6)

Les noms des modules et leurs invariants (C, D, F, U, S, M, K...) sont ceux
de RadEdit : ils ont été déplacés tels quels (git mv), pour garder l'historique.

Restent dans outils/RadEdit/ : l'interface (rad_gui, rad_gui_contacts), ses
réglages (rad_config, rad_reglages, rad_favoris, rad_config.ini), RadEdit web
(rad_session, rad_web) et l'outil de rapport (rad_rapport).

PLACE DANS L'ARCHITECTURE
-------------------------
    coeur/       cœur de SimulHub (sans Qt, sans processus)
    vue3d/       cœur 3D (VTK), bureau et serveur
    radcoeur/    <-- CE PAQUET : cœur .rad, RadEdit et SimulHub
    bureau/      interface de SimulHub
    outils/RadEdit/  RadEdit Legacy (interface Qt + Scintilla)

INVARIANTS
----------
  RC1 AUCUN IMPORT DE QT, NI DE RIEN QUI LANCE UN PROCESSUS. Seule la
      bibliothèque standard (tomllib compris) est permise : le paquet tourne
      dans le Python de SimulHub, dans l'image Docker de RadEdit web et dans
      les tests, sans dépendance.
  RC2 IMPORTS RELATIFS DANS LE PAQUET, NOM COMPLET DEHORS. Un module du
      paquet importe ses voisins par `from .rad_cartes import ...`. RadEdit
      et SimulHub écrivent `from radcoeur.rad_cartes import ...` ou
      `from radcoeur import rad_contacts`. JAMAIS `import rad_cartes` seul :
      Python chargerait alors le module une seconde fois sous un autre nom,
      `ErreurRadEdit` existerait en deux exemplaires, et un
      `except ErreurRadEdit` pourrait ne plus rien attraper, sans message.
      Un test le vérifie (tests/test_hub_radcoeur.py).
  RC3 LES DONNÉES DE L'UTILISATEUR RESTENT DANS outils/RadEdit/.
      DOSSIER_DONNEES ci-dessous y mène : rad_materiaux.json et
      rad_contacts.json y sont lus et écrits (M12, K12). Les fichiers LIVRÉS
      qui décrivent un module (rad_materiaux_lois.toml) suivent le module.
  RC4 L'ÉCRITURE D'UN .rad PASSE PAR rad_fichier SEUL (F3 écriture atomique,
      F4 sauvegarde dans _radedit, F6 contrôle avant écriture). SimulHub n'a
      pas d'autre chemin d'écriture vers un fichier de simulation.

================================================================================
"""

from pathlib import Path

__version__ = "1.7"

# Dossier de RadEdit, où vivent les bibliothèques de l'utilisateur (RC3).
# Calculé depuis l'emplacement réel du paquet : <SimulHub>/radcoeur/ ->
# <SimulHub>/outils/RadEdit/. Dans l'image Docker de RadEdit web, ce dossier
# n'existe pas ; RadEdit web n'utilise pas les bibliothèques.
DOSSIER_DONNEES = Path(__file__).resolve().parent.parent / "outils" / "RadEdit"
