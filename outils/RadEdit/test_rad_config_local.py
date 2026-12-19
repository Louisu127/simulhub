# -*- coding: utf-8 -*-
"""
================================================================================
CONTEXTE POUR REPRISE DU CODE — test_rad_config_local.py
version = 0.1 (2026-12-17)
================================================================================

Tests du fichier local de surcharge de RadEdit : N6 de rad_config.py (0.13)
et R7 de rad_reglages.py (0.2). La garantie principale : quand le .ini livré
déclare un fichier local, la boîte de préférences ne modifie plus JAMAIS le
livré, pour qu'une mise à jour de SimulHub puisse le remplacer.

Le .ini d'essai est celui de test_rad_favoris.py, plus la clé fichier_local.
================================================================================
"""

from __future__ import annotations

import pytest

from radcoeur.rad_config import ErreurConfiguration, charger, chemin_fichier_local
from rad_reglages import ENTETE_LOCAL, ErreurReglages, definir_valeurs
from test_rad_favoris import INI as INI_ANCIEN

__version__ = "0.2"  # 0.2 (2026-12-18, lot 6b) : rad_config importé de radcoeur

INI = INI_ANCIEN.replace("version = 0.9\n",
                         "version = 0.9\nfichier_local = rad_config_local.ini\n", 1)


@pytest.fixture
def ini(tmp_path):
    chemin = tmp_path / "rad_config.ini"
    chemin.write_text(INI, encoding="utf-8")
    return chemin


def _local(ini):
    return ini.parent / "rad_config_local.ini"


def test_local_absent_n_est_pas_une_erreur(ini):
    reglages = charger(ini)
    assert reglages.chemin_local == _local(ini).resolve()
    assert reglages.taille_police == 11


def test_preferences_ecrites_dans_le_local_seulement(ini):
    definir_valeurs(ini, [("affichage", "taille_police", "14"),
                          ("affichage", "police", "Consolas")])   # = livré
    assert ini.read_text(encoding="utf-8") == INI
    texte = _local(ini).read_text(encoding="utf-8")
    assert texte.startswith(ENTETE_LOCAL)
    assert "taille_police = 14" in texte
    assert "police = Consolas" not in texte      # R7 : pas d'écart, pas gardé
    assert charger(ini).taille_police == 14


def test_retour_a_la_valeur_livree_vide_le_local(ini):
    definir_valeurs(ini, [("affichage", "taille_police", "14")])
    definir_valeurs(ini, [("affichage", "taille_police", "11")])
    texte = _local(ini).read_text(encoding="utf-8")
    assert "taille_police" not in texte
    assert "\n[affichage]" not in texte


def test_valeur_invalide_n_ecrit_rien(ini):
    with pytest.raises(ErreurReglages):
        definir_valeurs(ini, [("affichage", "taille_police", "grand")])
    assert not _local(ini).exists()
    assert ini.read_text(encoding="utf-8") == INI


def test_section_inconnue_du_local_ignoree(ini):
    # Cas limite : section renommée par une mise à jour, et version tentée.
    _local(ini).write_text("[disparue]\ncle = 1\n[general]\nversion = 0.1\n",
                           encoding="utf-8")
    reglages = charger(ini)
    assert len(reglages.avertissements) == 2


def test_fichier_local_doit_etre_un_nom_simple(tmp_path):
    with pytest.raises(ErreurConfiguration):
        chemin_fichier_local(tmp_path / "rad_config.ini", "../ailleurs.ini")
    assert chemin_fichier_local(tmp_path / "rad_config.ini", "") is None


def test_ini_livre_declare_le_fichier_local():
    from pathlib import Path
    livre = Path(__file__).resolve().parent / "rad_config.ini"
    reglages = charger(livre)
    assert reglages.chemin_local is not None
    assert reglages.chemin_local.name == "rad_config_local.ini"
