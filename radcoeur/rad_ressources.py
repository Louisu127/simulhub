"""
================================================================================
SimulHub — radcoeur/rad_ressources.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 0.4 (2026-12-20, bibliothèques indépendantes des CFG) ; 0.3 (2026-12-19 : empreinte d'une bibliothèque, RS5) ; 0.2
          (2026-12-18, lot 6c : bibliothèque de contacts) ; 0.1
          (2026-12-18, lot 6b : matériau de la bibliothèque depuis la page
          Modèle)
================================================================================

RÔLE DE CE MODULE
-----------------
Charger, pour SimulHub, ce dont la composition de cartes a besoin et que
RadEdit charge au démarrage :
  - les réglages de rad_config.ini (cfg_radioss, chaîne des versions,
    chemins des bibliothèques), par rad_config (choix L6-a de Louis : UNE
    seule source, le .ini de RadEdit) ;
  - le catalogue des cartes, lu dans les .cfg d'OpenRADIOSS ;
  - le schéma des lois et la bibliothèque de matériaux de l'utilisateur ;
  - (0.2) la bibliothèque de recettes de contact et les bases
    d'identifiants de la section [contacts] de rad_config.ini.

RadEdit fait ce chargement dans rad_gui (Fenetre.__init__ et demarrer) ; il
n'y a pas touché ici pour que RadEdit Legacy reste tel quel.

PAQUET
------
Module du paquet commun radcoeur/ (RC1–RC4) : bibliothèque standard seule,
imports relatifs.

INVARIANTS
----------
  RS1 JAMAIS D'EXCEPTION. Un défaut (réglages invalides, .cfg introuvables,
      schéma faux, bibliothèque illisible) devient un MOTIF lisible dans
      `Ressources.motif_materiaux` (ou `motif_contacts`, 0.2) : la page Modèle reste utilisable pour
      tout le reste (comme G11 de rad_gui pour RadEdit).
  RS2 RIEN N'EST ÉCRIT. Seuls les éditeurs partagés enregistrent les fichiers.
  RS6 L'absence de CFG bloque la composition des cartes. Les bibliothèques
      restent lisibles et importables à partir de leur schéma JSON.
  RS3 MÊMES CHEMINS QUE RadEdit : le .ini, la bibliothèque et le schéma sont
      ceux que RadEdit utiliserait sur le même poste (rad_config.ini, puis
      les défauts de rad_materiaux), pour que les deux montrent la même
      bibliothèque.
  RS4 LE CATALOGUE EST LU UNE FOIS (quelques secondes pour les .cfg) ; la
      bibliothèque, petite, est RELUE à chaque ouverture de la boîte
      (`relire_bibliotheque`) : un matériau ajouté dans RadEdit Legacy
      pendant la session est vu sans redémarrer SimulHub.
  RS5 (0.3) EMPREINTE D'UNE BIBLIOTHÈQUE (SHA-256 des octets, vide si le
      fichier n'existe pas) : les éditeurs de bibliothèques (bureau/
      hub_bib_materiaux, hub_bib_contacts) la notent à l'ouverture et
      refusent d'enregistrer si elle a changé, pour que SimulHub et RadEdit
      ouverts ensemble ne s'écrasent pas l'un l'autre.

================================================================================
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from . import rad_config, rad_contacts, rad_materiaux
from .rad_cartes import ErreurRadEdit, charger_catalogue

__version__ = "0.4"


@dataclass
class Ressources:
    """Ce que la composition d'un matériau demande (RS1 : jamais d'exception)."""

    reglages: object | None = None          # rad_config.Reglages
    catalogue: object | None = None         # rad_cartes.Catalogue
    schema: object | None = None            # rad_materiaux.Schema
    materiaux: list = field(default_factory=list)
    chemin_bibliotheque: Path | None = None
    # Vide quand un matériau de la bibliothèque peut être composé ; sinon la
    # raison, présentable telle quelle.
    motif_materiaux: str = ""
    # (0.2) Contacts : bibliothèque de recettes et motif d'indisponibilité.
    contacts: object | None = None          # rad_contacts.Bibliotheque
    chemin_contacts: Path | None = None
    motif_contacts: str = ""
    # Remarques non bloquantes (bibliothèque partiellement lue, .ini local).
    avertissements: list[str] = field(default_factory=list)
    motif_catalogue: str = ""             # RS6 : distinct d'une liste vide

    @property
    def materiaux_disponibles(self) -> bool:
        """Vrai si la boîte « Matériau de la bibliothèque » peut servir."""
        return not self.motif_materiaux

    @property
    def contacts_disponibles(self) -> bool:
        """Vrai si la boîte « Contact de la bibliothèque » peut servir (0.2)."""
        return not self.motif_contacts


def charger(chemin_ini: Path | None = None) -> Ressources:
    """Réglages, catalogue, schéma et bibliothèque de matériaux (RS1–RS3).

    `chemin_ini` : rad_config.ini à lire ; None = celui de RadEdit (RS3).
    Ne lève jamais : un défaut est rendu dans `motif_materiaux` (RS1).
    """
    ressources = Ressources()
    try:
        reglages = rad_config.charger(chemin_ini)
    except ErreurRadEdit as erreur:
        ressources.motif_materiaux = f"Réglages de RadEdit illisibles : {erreur}"
        ressources.motif_contacts = ressources.motif_materiaux
        return ressources
    ressources.reglages = reglages
    ressources.avertissements += list(reglages.avertissements)

    try:
        ressources.catalogue = charger_catalogue(
            reglages.cfg_radioss, reglages.version_radioss, reglages.chaine_versions,
            cartes_moteur=reglages.cartes_moteur)
    except ErreurRadEdit as erreur:
        ressources.motif_catalogue = (
            f"Catalogue des cartes indisponible : {erreur} (clé cfg_radioss de "
            "rad_config.ini, ou de son fichier local).")

    ressources.chemin_bibliotheque = (reglages.bibliotheque_materiaux
                                      or rad_materiaux.chemin_bibliotheque_par_defaut())
    return relire_bibliotheque(ressources)


def relire_bibliotheque(ressources: Ressources) -> Ressources:
    """Relit le schéma et les bibliothèques, sans relire le catalogue (RS4).

    Rend le même objet, mis à jour. Sans CFG, le motif de composition
    reste visible après chaque import (RS6).
    """
    if ressources.reglages is None:
        return ressources
    ressources.motif_materiaux = ""
    ressources.materiaux = []
    ressources.contacts = None
    try:
        ressources.schema = rad_materiaux.charger_schema(
            ressources.reglages.lois_materiaux or rad_materiaux.chemin_schema_par_defaut())
        ressources.materiaux, avertissement = rad_materiaux.charger_bibliotheque(
            ressources.schema, ressources.chemin_bibliotheque)
    except ErreurRadEdit as erreur:
        ressources.schema = None
        ressources.motif_materiaux = f"Schéma des lois de matériaux invalide : {erreur}"
        # La table des unités des contacts est celle du schéma.
        ressources.motif_contacts = ressources.motif_materiaux
        return ressources
    if avertissement and avertissement not in ressources.avertissements:
        ressources.avertissements.append(avertissement)
    if not ressources.materiaux:
        ressources.motif_materiaux = (
            f"La bibliothèque de matériaux est vide ({ressources.chemin_bibliotheque}). "
            "Elle se remplit par « Bibliothèques > Matériaux… » de la page Modèle, ou dans "
            "RadEdit Legacy (menu Carte).")
    _relire_contacts(ressources)
    if ressources.motif_catalogue:
        ressources.motif_materiaux = ressources.motif_catalogue
        if ressources.reglages.contacts is not None:
            ressources.motif_contacts = ressources.motif_catalogue
    return ressources


def _relire_contacts(ressources: Ressources) -> None:
    """Bibliothèque de contacts et son motif (0.2). Schéma déjà chargé."""
    reglages = ressources.reglages
    ressources.motif_contacts = ""
    ressources.contacts = None
    if reglages.contacts is None:
        ressources.motif_contacts = (reglages.motif_contacts
                                     or "Section [contacts] absente de rad_config.ini.")
        return
    ressources.chemin_contacts = reglages.contacts.bibliotheque or rad_contacts.chemin_par_defaut()
    bibliotheque, avertissement = rad_contacts.charger(ressources.chemin_contacts)
    ressources.contacts = bibliotheque
    if avertissement and avertissement not in ressources.avertissements:
        ressources.avertissements.append(avertissement)
    if not bibliotheque.contacts:
        ressources.motif_contacts = (
            f"La bibliothèque de contacts est vide ({ressources.chemin_contacts}). "
            "Elle se remplit par « Bibliothèques > Contacts… » de la page Modèle, ou dans "
            "RadEdit Legacy (menu Carte).")


def empreinte_bibliotheque(chemin: Path | None) -> str:
    """SHA-256 du fichier, ou chaîne vide s'il n'existe pas (RS5).

    Un fichier illisible (droits) donne aussi une chaîne vide : l'éditeur
    comparera deux vides et laissera rad_materiaux / rad_contacts signaler
    l'échec d'écriture, avec leur propre message.
    """
    if chemin is None:
        return ""
    try:
        return hashlib.sha256(Path(chemin).read_bytes()).hexdigest()
    except OSError:
        return ""
