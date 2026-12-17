# -*- coding: utf-8 -*-
"""
================================================================================
SimulHub — test_hub_reglages_local.py — CONTEXTE POUR REPRISE DU CODE
VERSION : 1.0 (2026-12-17)
================================================================================

CE QUE CE FICHIER VÉRIFIE
-------------------------
Les réglages personnels séparés du .ini livré (hub_reglages 1.13, R10 à R12 ;
I22 de hub_core). La garantie principale : le .ini LIVRÉ n'est jamais
modifié quand il déclare un fichier local, pour qu'une mise à jour puisse le
remplacer sans perdre les réglages de l'utilisateur.

Les .ini de ces tests écrivent leurs chemins avec « / » : ils valent ainsi
sous Windows comme sous Linux (I20), voir la mémoire « tests Windows ».
================================================================================
"""

from __future__ import annotations

import pytest

from coeur.hub_core import charger_configuration
from coeur.hub_reglages import (
    ENTETE_LOCAL,
    ErreurReglages,
    chemin_local_de,
    enregistrer_reglages,
    est_personnelle,
    lire_valeurs_effectives,
    lire_valeurs_ini,
    migrer_reglages,
    motifs_personnels,
    sauvegarder_reglages,
)

__version__ = "1.0"

LIVRE = """; Fichier livré, commenté : ne doit jamais changer.
[general]
profondeur_etude = 3
prefixe_ignore = _
fichier_local = hub_config_local.ini
cles_personnelles = general.profondeur_etude, racines.*,
    outil:*.commande

[racines]
r1 = etudes
r2 = exemples

[etape:modele]
libelle = Modèle
motif = (?P<base>.+)\\.pmx
ordre = 10
depart = non
outil_defaut = tableur

[outil:tableur]
libelle = Tableur
commande = tableur.exe "{fichier}"
"""


@pytest.fixture
def ini(tmp_path):
    chemin = tmp_path / "hub_config.ini"
    chemin.write_text(LIVRE, encoding="utf-8")
    return chemin


def _local(ini):
    return ini.parent / "hub_config_local.ini"


def test_chemin_local_lu_dans_le_livre(ini):
    assert chemin_local_de(ini) == _local(ini).resolve()


def test_le_livre_n_est_jamais_modifie(ini):
    enregistrer_reglages(ini, [("outil:tableur", "commande", "autre.exe")])
    assert ini.read_text(encoding="utf-8") == LIVRE
    texte = _local(ini).read_text(encoding="utf-8")
    assert texte.startswith(ENTETE_LOCAL)
    assert "commande = autre.exe" in texte
    config = charger_configuration(ini)
    assert config.outils["tableur"].commande == "autre.exe"


def test_valeur_egale_au_livre_retiree_du_local(ini):
    enregistrer_reglages(ini, [("general", "profondeur_etude", "1")])
    assert "profondeur_etude = 1" in _local(ini).read_text(encoding="utf-8")
    # Revenir à la valeur livrée retire l'écart (R10), section vide comprise.
    enregistrer_reglages(ini, [("general", "profondeur_etude", "3")])
    assert "profondeur_etude" not in _local(ini).read_text(encoding="utf-8")
    assert "general" not in lire_valeurs_ini(_local(ini))


def test_champ_vide_rend_la_valeur_livree(ini):
    enregistrer_reglages(ini, [("general", "profondeur_etude", "1")])
    enregistrer_reglages(ini, [("general", "profondeur_etude", "")])
    assert charger_configuration(ini).profondeur_etude == 3


def test_racines_ecrites_en_entier(ini):
    # Retirer l'exemple (r2) : toute la liste va dans le local (I22 b).
    enregistrer_reglages(ini, [("racines", "r2", "")])
    effectives = lire_valeurs_effectives(ini)["racines"]
    assert effectives == [("r1", "etudes")]
    assert [p.name for p in charger_configuration(ini).racines] == ["etudes"]


def test_racines_revenues_au_livre_retirees_du_local(ini):
    enregistrer_reglages(ini, [("racines", "r2", "")])
    enregistrer_reglages(ini, [("racines", "r2", "exemples")])
    assert "racines" not in lire_valeurs_ini(_local(ini))


def test_toutes_les_racines_retirees_restent_retirees(ini):
    # Cas limite : section [racines] vide, qui doit survivre au ménage des
    # sections vides, y compris lors d'un enregistrement suivant.
    enregistrer_reglages(ini, [("racines", "r1", ""), ("racines", "r2", "")])
    assert charger_configuration(ini).racines == []
    enregistrer_reglages(ini, [("outil:tableur", "commande", "x.exe")])
    assert charger_configuration(ini).racines == []


def test_modification_invalide_n_ecrit_rien(ini):
    enregistrer_reglages(ini, [("general", "profondeur_etude", "1")])
    avant = _local(ini).read_text(encoding="utf-8")
    with pytest.raises(ErreurReglages):
        enregistrer_reglages(ini, [("general", "profondeur_etude", "beaucoup")])
    assert _local(ini).read_text(encoding="utf-8") == avant


def test_section_inconnue_du_livre_refusee(ini):
    with pytest.raises(ErreurReglages):
        enregistrer_reglages(ini, [("outil:fantome", "commande", "x")])
    assert not _local(ini).exists()


def test_sans_fichier_local_le_livre_est_edite(tmp_path):
    ini = tmp_path / "hub_config.ini"
    ini.write_text(LIVRE.replace("fichier_local = hub_config_local.ini\n", ""),
                   encoding="utf-8")
    assert enregistrer_reglages(ini, [("general", "profondeur_etude", "2")]) == ini.resolve()
    assert "profondeur_etude = 2" in ini.read_text(encoding="utf-8")


def test_sauvegarde_du_local(ini):
    assert sauvegarder_reglages(ini) is None          # rien encore
    enregistrer_reglages(ini, [("general", "profondeur_etude", "1")])
    copie = sauvegarder_reglages(ini)
    assert copie.name == "hub_config_local.ini.sauvegarde"


def test_motifs_sur_plusieurs_lignes(ini):
    motifs = motifs_personnels(ini)
    assert motifs == ["general.profondeur_etude", "racines.*", "outil:*.commande"]
    assert est_personnelle("outil:tableur", "Commande", motifs)
    assert not est_personnelle("etape:modele", "motif", motifs)


def test_migration_reprend_seulement_les_cles_personnelles(ini, tmp_path):
    ancien = tmp_path / "ancien.ini"
    ancien.write_text(
        LIVRE.replace("fichier_local = hub_config_local.ini\n", "")
             .replace("r2 = exemples", "r2 = mes_etudes")
             .replace('tableur.exe "{fichier}"', 'C:/Office/excel.exe "{fichier}"')
             .replace("(?P<base>.+)\\.pmx", "(?P<base>.+)\\.PMX_ancien"),
        encoding="utf-8")
    rapport = migrer_reglages(ancien, ini)
    repris = {(s, c) for s, c, _ in rapport.reprises}
    assert ("outil:tableur", "commande") in repris
    assert ("racines", "r2") in repris
    # La règle de classement modifiée est listée, jamais recopiée (R12).
    assert [(s, c) for s, c, _, _ in rapport.ecartees] == [("etape:modele", "motif")]
    config = charger_configuration(ini)
    assert config.outils["tableur"].commande.startswith("C:/Office")
    assert [p.name for p in config.racines] == ["etudes", "mes_etudes"]
    assert ini.read_text(encoding="utf-8") == LIVRE


def test_migration_sans_ecart_n_ecrit_rien(ini, tmp_path):
    ancien = tmp_path / "ancien.ini"
    ancien.write_text(LIVRE, encoding="utf-8")
    rapport = migrer_reglages(ancien, ini)
    assert rapport.reprises == [] and rapport.fichier is None
    assert not _local(ini).exists()


def test_migration_refuse_le_fichier_en_service(ini):
    with pytest.raises(ErreurReglages):
        migrer_reglages(ini, ini)


def test_lecture_effective_sans_local_rend_le_livre(ini):
    assert lire_valeurs_effectives(ini) == lire_valeurs_ini(ini)
